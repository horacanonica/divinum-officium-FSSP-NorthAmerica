use utf8;
use Test::More;
use FindBin qw($Bin);
use lib "$Bin/../web/cgi-bin";

# Exercise real calendar precedence and psalmody, not just synthetic ranks.
$Bin = "$Bin/../web/cgi-bin/horas";
our $datafolder = "$Bin/../../www/horas";
our ($lang1, $lang2, $langfb) = ('Latin', 'English', 'English');
our $testmode = 'regular';
our ($version, $hora, $winner, $vespera, $dayofweek, $label, $column);
require "$Bin/../DivinumOfficium/SetupString.pl";
require "$Bin/../DivinumOfficium/dialogcommon.pl";
require "$Bin/horascommon.pl";
require "$Bin/horas.pl";
require "$Bin/specmatins.pl";
require "$Bin/specials.pl";

sub check_compline {
  my ($calendar, $date, $expected_office, $expected_vespers, $expected_psalms) = @_;
  $version = "Rubrics 1960 - $calendar";
  $hora = 'Completorium';
  $label = 'Psalmi';
  precedence($date);
  setsecondcol();
  $column = 0;    # Do not generate the HTML build trace.
  my $description = "$calendar $date";
  is($winner, $expected_office, "$description winning office");
  is($vespera, $expected_vespers, "$description Vespers");
  for my $lang ('Latin', 'English') {
    my (undef, $psalms) = split /;;/, psalmi_minor($lang)->[0], 2;
    is($psalms, $expected_psalms, "$description $lang Compline psalms");
  }
}

my $saturday = '87;102(1-12);102(13-22)';
my $sunday = '4;90;133';

# Rubrics 166b: first Vespers of a Sunday do not imply Sunday Compline,
# even when the Sunday is I class (rank 6.01).
for my $calendar ('1960', 'FSSP USA', 'Sacramento', 'Quincy', 'Guadalajara') {
  check_compline($calendar, '12-19-2026', 'Tempora/Adv4-0.txt', 1, $saturday);
  check_compline($calendar, '12-20-2026', 'Tempora/Adv4-0.txt', 3, $sunday);
}
# Ordinary Sunday carrying the explicit Psalmi Dominica directive.
check_compline('1960', '07-11-2026', 'Tempora/Pent07-0.txt', 1, $saturday);

# Rubric 167b/h: actual first-class feasts still take Sunday Compline.
check_compline('1960', '12-07-2024', 'Sancti/12-08.txt', 1, $sunday);
check_compline('Sacramento', '12-12-2026', 'Sancti/12-12s.txt', 3, $sunday);
check_compline('Diocese of Colorado Springs', '12-19-2026', 'Sancti/12-19ndc.txt', 3, $sunday);
check_compline('1960', '12-24-2022', 'Sancti/12-25.txt', 1, $sunday);
# Pentecost has a special festal office (rubric 165a).
check_compline('1960', '05-23-2026', 'Tempora/Pasc7-0.txt', 1, $sunday);

done_testing();
