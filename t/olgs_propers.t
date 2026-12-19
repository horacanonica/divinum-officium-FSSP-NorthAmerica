use utf8;
use Test::More;
use FindBin qw($Bin);
use lib "$Bin/../web/cgi-bin";

$Bin = "$Bin/../web/cgi-bin/horas";
our $datafolder = "$Bin/../../www/horas";
our ($lang1, $lang2, $langfb) = ('Latin', 'English', 'English');
our $testmode = 'regular';
our ($version, $hora, $winner, $rank, $vespera, $commemoratio, $commemoratio1, $commune, $rule, $missa, $column, $label);
our (%winner, %commune);
require "$Bin/../DivinumOfficium/SetupString.pl";
require "$Bin/../DivinumOfficium/dialogcommon.pl";
require "$Bin/horascommon.pl";
require "$Bin/horas.pl";
require "$Bin/specmatins.pl";
require "$Bin/specials.pl";

my @calendars = ('OLG Seminary', 'Our Lady of Guadalupe Seminary Denton NE');
my @feasts = (
  ['01-18', '01-17', '01-18ndcp', 'C8', qr/síngulos annos/],
  ['11-04', '11-03', '11-04nl1', 'C4', qr/sancti C[áa]r[óo]li/i],
);

# Both seminary menu entries must have the same proper feasts. Exercise
# several weekdays, including the Jan 18 Sunday in 2026 and Nov 4 Sunday in 2029.
for my $calendar (@calendars) {
  $version = "Rubrics 1960 - $calendar";
  for my $feast (@feasts) {
    my ($date, $eve, $file, $common, $collect_pattern) = @$feast;
    for my $year (2026 .. 2029) {
      my $case = "$calendar $date-$year";
      for my $day_hour (["$eve-$year", 'Vespera', 1], ["$date-$year", 'Laudes', 2],
        ["$date-$year", 'Vespera', 3], ["$date-$year", 'Completorium', 3])
      {
        my ($mdy, $hour, $v) = @$day_hour;
        $hora = $hour;
        precedence($mdy);
        my $description = "$calendar $mdy $hour";
        is($winner, "Sancti/$file.txt", "$description proper");
        cmp_ok($rank, '==', 6, "$description I class");
        is($commune, "Commune/$common.txt", "$description common");
        is($vespera, $v, "$description Vespers");
        like($winner{Oratio} || $commune{Oratio}, $collect_pattern, "$description proper collect");
        unlike(join(' ', $commemoratio || '', $commemoratio1 || ''), qr/01-18r|11-04cc/, "$description no ordinary saint commemoration");
        if ($hour eq 'Completorium') {
          $label = 'Psalmi';
          $column = 0;
          my (undef, $psalms) = split /;;/, psalmi_minor('Latin')->[0], 2;
          is($psalms, '4;90;133', "$description festal Compline");
        }
      }
      $hora = 'Matutinum';
      precedence("$date-$year");
      like($rule, qr/9 lectiones/, "$case nine lessons");
      for my $lesson (4 .. 6) {
        ok($winner{"Lectio$lesson"} || $commune{"Lectio$lesson"}, "$case lesson $lesson present");
      }
    }
  }
}

# Test Mass precedence and actual Mass data separately from the Office.
{
  local $missa = 1;
  local $datafolder = "$Bin/../../www/missa";
  $hora = 'Missa';
  for my $calendar (@calendars) {
    $version = "Rubrics 1960 - $calendar";
    for my $feast (@feasts) {
      my ($date, undef, $file, $common, $collect_pattern) = @$feast;
      for my $year (2026 .. 2029) {
        precedence("$date-$year");
        my $description = "$calendar $date-$year Mass";
        is($winner, "Sancti/$file.txt", "$description proper");
        cmp_ok($rank, '==', 6, "$description I class");
        is($commune, "Commune/$common.txt", "$description common");
        like($winner{Oratio} || $commune{Oratio}, $collect_pattern, "$description proper collect");
        my $introit = $common eq 'C8' ? qr/Terríbilis est locus/ : qr/Státuit ei Dóminus/;
        like($winner{Introitus} || $commune{Introitus}, $introit, "$description introit");
        unlike(join(' ', $commemoratio || '', $commemoratio1 || ''), qr/01-18r|11-04cc/, "$description no ordinary saint commemoration");
      }
    }
  }
}

# The feasts must remain local to the seminary, not leak into its diocese,
# another Lincoln parish, the FSSP province or the universal baseline.
$hora = 'Laudes';
for my $calendar ('1960', 'FSSP', 'FSSP USA', 'Diocese of Lincoln', 'St. Francis of Assisi Church Lincoln NE') {
  $version = "Rubrics 1960 - $calendar";
  precedence('01-18-2027');
  isnt($winner, 'Sancti/01-18ndcp.txt', "$calendar no seminary chapel dedication");
  precedence('11-04-2026');
  cmp_ok($rank, '<', 6, "$calendar St Charles not I class");
}

done_testing();
