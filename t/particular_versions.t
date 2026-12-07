use strict;
use warnings;
use Test::More;
use FindBin qw($Bin);
use lib "$Bin/../web/cgi-bin";
use DivinumOfficium::RunTimeOptions qw(check_version);

# Exercise the real dialog loader and version validator without requiring a CGI
# engine. Only the stock dialog parser is stubbed, because it loads Date::Calc.
our ($datafolder, %_dialog);
$Bin = "$Bin/../web/cgi-bin/horas";
$INC{"$Bin/../DivinumOfficium/SetupString.pl"} = 1;
sub setupstring {
  my (undef, $name) = @_;
  open my $fh, '<:encoding(UTF-8)', "$datafolder/$name" or die $!;
  my %sections;
  while (<$fh>) {
    if (/^\[versions\]/) {
      $sections{versions} = <$fh>;
      last;
    }
  }
  return \%sections;
}
require "$Bin/../DivinumOfficium/dialogcommon.pl";

for my $type ('horas', 'missa') {
  local %_dialog;
  $datafolder = "$Bin/../../www/$type";
  my @versions = getdialog('versions');
  for my $local ('Sacramento', 'Guadalajara', 'FSSP USA') {
    my $v = "Rubrics 1960 - $local";
    is(scalar(grep { $_ eq $v } @versions), 1, "$type lists $local once");
    is(check_version($v, $type eq 'missa'), $v, "$type accepts $local");
  }
  is(check_version('Rubrics 1960 - 1960', $type eq 'missa'), 'Rubrics 1960 - 1960', "$type accepts stock 1960");
}
done_testing();
