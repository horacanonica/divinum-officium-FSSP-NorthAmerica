use strict;
use warnings;
use Test::More;
use FindBin;
use lib "$FindBin::Bin/../docker";
use PublicWebPolicy qw(public_cgi canonical_ordo_snapshot);

is public_cgi('/cgi-bin/horas/officium.pl'), 'horas/officium.pl', 'public hour';
is public_cgi('/cgi-bin/missa/missa.pl'), 'missa/missa.pl', 'public mass';
is public_cgi('/cgi-bin/horas/offline_pack.pl'), 'horas/offline_pack.pl', 'public PWA';
ok !defined(public_cgi('/cgi-bin/horas/not-published.pl')), 'unlisted CGI is not routed';
my $opts = { 'Rubrics 1960 - Sacramento' => 'rubrics-1960-sacramento' };
my $req = { REQUEST_METHOD => 'GET',
  QUERY_STRING => 'kmonth=14&kyear=2028&version=Rubrics+1960+-+Sacramento' };
is canonical_ordo_snapshot($req, $opts), '2028-rubrics-1960-sacramento.html', 'canonical year';
ok !defined(canonical_ordo_snapshot({%$req, REQUEST_METHOD => 'POST'}, $opts)), 'POST renders normally';
ok !defined(canonical_ordo_snapshot({%$req, HTTP_COOKIE => 'prefs=1'}, $opts)), 'preferences bypass snapshot';
ok !defined(canonical_ordo_snapshot({%$req, QUERY_STRING => $req->{QUERY_STRING} . '&format=ical'}, $opts)), 'other representations bypass snapshot';
ok !defined(canonical_ordo_snapshot({%$req, QUERY_STRING => $req->{QUERY_STRING} . '&compare=1'}, $opts)), 'comparisons bypass snapshot';
ok !defined(canonical_ordo_snapshot($req, {})), 'unregistered version has no snapshot';
done_testing;
