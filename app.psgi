use strict;
use warnings;
use Encode qw(encode_utf8);
use Fcntl qw(LOCK_EX LOCK_NB);
use JSON::PP qw(decode_json);
use Plack::App::CGIBin;
use Plack::App::File;

my $app_root = '/var/www';
my $cache_dir;
if (open my $build, '<:raw', "$app_root/web/buildinfo") {
    local $/;
    my $meta = eval { decode_json(<$build>) };
    if (ref($meta) eq 'HASH' && ($meta->{commit} // '') =~ /\A[0-9a-f]{40,64}\z/) {
        $cache_dir = "$app_root/web/ordo-cache/$meta->{commit}";
    }
}
my $registry = "$app_root/web/www/Tabulae";

$ENV{PERL5LIB} = join ':', "$app_root/web/cgi-bin", "$app_root/web/DivinumOfficium";
unshift @INC, $app_root, "$app_root/web/cgi-bin";
require PublicWebPolicy;
require DivinumOfficium::Lexicon;
DivinumOfficium::Lexicon::preload();

my (%cache_keys, %seen_keys);
for my $name ('data.txt', 'data.particular.txt') {
    open my $fh, '<:encoding(UTF-8)', "$registry/$name" or next;
    while (my $line = <$fh>) {
        next if $line =~ /\A(?:#|version,)/;
        my ($version) = split /,/, $line, 2;
        next unless defined($version) && $line =~ /,/ && !exists $cache_keys{$version};
        my $key = lc($version);
        $key =~ s/[^a-z0-9]+/-/g;
        $key =~ s/\A-|-\z//g;
        if (exists $seen_keys{$key}) {
            $cache_keys{$seen_keys{$key}} = undef;
            $cache_keys{$version} = undef;
        } else {
            $seen_keys{$key} = $version;
            $cache_keys{$version} = $key;
        }
    }
}

my $cgi = Plack::App::CGIBin->new(root => "$app_root/web/cgi-bin", exec_cb => sub { 1 })->to_app;
my $static = Plack::App::File->new(root => "$app_root/web")->to_app;

sub plain_response {
    my ($status, $body, @headers) = @_;
    return [$status, ['Content-Type' => 'text/plain; charset=utf-8',
                      'Cache-Control' => 'no-store', @headers], [$body]];
}

sub snapshot {
    my ($file) = @_;
    open my $fh, '<:encoding(UTF-8)', $file or return;
    local $/;
    my $content = <$fh>;
    close $fh;
    return unless defined($content) && length($content);
    my $bytes = encode_utf8($content);
    return [200, ['Content-Type' => 'text/html; charset=utf-8',
                  'Content-Length' => length($bytes), 'X-Ordo-Cache' => 'HIT',
                  'Cache-Control' => 'private, no-store'], [$bytes]];
}

sub {
    my ($env) = @_;
    my $path = $env->{PATH_INFO} // '/';
    return plain_response(400, "Bad request.\n") if $path =~ m{//|(?:\A|/)\.{1,2}(?:/|\z)|[\\\x00-\x1f\x7f]};
    if ($path eq '/healthz') {
        return plain_response(200, "ok\n");
    }
    if ($path =~ m{\A/(?:cgi-bin|ordo-cache)(?:/|\z)}i) {
        my $script = PublicWebPolicy::public_cgi($path);
        return plain_response(404, "Not found.\n") unless defined $script;
        my $method = $env->{REQUEST_METHOD} // '';
        return plain_response(405, "Method not allowed.\n", Allow => 'GET, HEAD, POST')
          unless $method eq 'GET' || $method eq 'HEAD' || $method eq 'POST';
        return plain_response(414, "Query too long.\n") if length($env->{QUERY_STRING} // '') > 16384;
        if ($method eq 'POST') {
            my $len = $env->{CONTENT_LENGTH} // '';
            return plain_response(411, "Content length required.\n") unless $len =~ /\A[0-9]+\z/;
            return plain_response(413, "Request too large.\n") if $len > 65536;
        }

        if (defined $cache_dir && $script eq 'horas/kalendar.pl') {
            my $name = PublicWebPolicy::canonical_ordo_snapshot($env, \%cache_keys);
            if (defined $name) {
                my $file = "$cache_dir/$name";
                if (-f $file && !-l $file && -s $file && -s $file <= 4 * 1024 * 1024) {
                    my $cached = snapshot($file);
                    return $cached if $cached;
                }
            }
        }

        # At most one costly render per Machine. Keep another worker free for
        # regular Hours and Mass instead of waiting here while holding a worker.
        my $lane;
        if ($script eq 'horas/kalendar.pl' || $script eq 'horas/offline_pack.pl') {
            unless (open($lane, '>>', "$app_root/run/render.lock")
                && flock($lane, LOCK_EX | LOCK_NB)) {
                return plain_response(503, "Calendar service busy; please retry.\n", 'Retry-After' => 3);
            }
        }

        my ($dir) = split m{/}, $script, 2;
        return plain_response(503, "Service unavailable.\n") unless chdir "$app_root/web/cgi-bin/$dir";
        $env->{PATH_INFO} = "/$script";
        return $cgi->($env);
    }

    $env->{PATH_INFO} = '/index.html' if $path eq '/' || $path eq '';
    $env->{PATH_INFO} = '/pwa/index.html' if $path eq '/pwa' || $path eq '/pwa/';
    return $static->($env);
};
