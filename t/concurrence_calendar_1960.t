use utf8;
use Test::More;
use FindBin qw($Bin);
use lib "$Bin/../web/cgi-bin";

# Match the application's own data paths, without requiring a CGI server.
$Bin = "$Bin/../web/cgi-bin/horas";
our $datafolder = "$Bin/../../www/horas";
our ($lang1, $lang2, $langfb) = ('Latin', 'Latin', 'English');
our $testmode = 'regular';
require "$Bin/../DivinumOfficium/SetupString.pl";
require "$Bin/../DivinumOfficium/dialogcommon.pl";
require "$Bin/horascommon.pl";
require "$Bin/horas.pl";
require "$Bin/specmatins.pl";

sub check_office {
  my ($calendar, $date, $hour, $expected, $commem, $vespers) = @_;
  our ($version, $hora, $winner, $commemoratio, $vespera);
  $version = "Rubrics 1960 - $calendar";
  $hora = $hour;
  precedence($date);
  my $label = "$calendar $date $hour";
  is($winner, $expected, "$label office");
  is($commemoratio || '', $commem, "$label commemoration");
  is($vespera, $vespers, "$label vespers") if defined $vespers;
}

for my $calendar ('Sacramento', 'Our Lady of Guadalupe Seminary Denton NE') {
  check_office($calendar, '12-12-2026', 'Vespera', 'Sancti/12-12s.txt', 'Tempora/Adv3-0.txt', 3);
  check_office($calendar, '12-13-2026', 'Laudes', 'Tempora/Adv3-0.txt', '', undef);
}
check_office('FSSP USA', '12-12-2026', 'Vespera', 'Tempora/Adv3-0.txt', '', 1);
check_office('1960', '12-05-2026', 'Vespera', 'Tempora/Adv2-0.txt', '', 1);
check_office('1960', '12-08-2029', 'Vespera', 'Sancti/12-08.txt', 'Tempora/Adv2-0.txt', 3);

# 1960 RG 108-109: the local II-class feast wins the day, but is not
# commemorated at First Vespers of the Ascension.
for my $case (
  ['Archdiocese of Cincinnati', '05-13-2026'],
  ['Holy Family Church Dayton OH', '05-13-2026'],
  ['Guadalajara', '05-16-2012'],
  ['1960', '05-13-2026'],
) {
  check_office(@$case, 'Vespera', 'Tempora/Pasc5-4.txt', '', 1);
  our @dayname;
  unlike(join(' ', @dayname), qr/commemoratio de praecedenti|commemoratio de præcedenti|Commemoratio: S\./i,
    "@$case Vespers metadata does not announce a saint commemoration");
}

done_testing();
