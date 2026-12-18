package PublicWebPolicy;

use strict;
use warnings;
use Exporter qw(import);
use Encode qw(decode FB_CROAK);

our @EXPORT_OK = qw(public_cgi canonical_ordo_snapshot);
my %public_cgi = map { ("/cgi-bin/$_" => $_) } qw(
  horas/officium.pl horas/Pofficium.pl horas/Cofficium.pl horas/kalendar.pl
  horas/popup.pl horas/offline_pack.pl
  missa/missa.pl missa/Cmissa.pl missa/mpopup.pl
);

sub public_cgi { return $public_cgi{$_[0] // ''}; }

# Registry names are resolved to server-owned cache names. A normalization
# collision means neither name is eligible for an old-format snapshot.
sub canonical_ordo_snapshot {
  my ($env, $keys) = @_;
  return unless ($env->{REQUEST_METHOD} // '') eq 'GET';
  return if length($env->{HTTP_COOKIE} // '');
  my $query = $env->{QUERY_STRING} // '';
  return if length($query) > 1024;
  my %values;

  for my $pair (split /&/, $query, -1) {
    my ($key, $raw) = split /=/, $pair, 2;
    return unless defined($raw) && $key =~ /\A(?:kmonth|kyear|version)\z/ && !exists $values{$key};
    return if $raw =~ /%(?![0-9a-fA-F]{2})/;
    $raw =~ tr/+/ /;
    $raw =~ s/%([0-9a-fA-F]{2})/chr(hex($1))/ge;
    my $v = eval { decode('UTF-8', $raw, FB_CROAK) };
    return unless defined $v;
    $values{$key} = $v;
  }
  return unless keys(%values) == 3 && $values{kmonth} eq '14';
  my ($year, $name) = @values{qw(kyear version)};
  return unless $year =~ /\A[0-9]{4}\z/ && $year > 1582;
  return unless exists $keys->{$name};
  my $key = $keys->{$name};
  return unless defined($key) && $key =~ /\A[a-z0-9]+(?:-[a-z0-9]+)*\z/;
  return "$year-$key.html";
}

1;
