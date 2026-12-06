use strict;
use warnings;

use Test::Simple tests => 3;
use FindBin;

our (
  $version, $hora, $dayofweek, $vespera, $winner, $rule, $communerule,
  $rank, $laudes, $day, $year, $label, @dayname, %winner, %winner2,
);

sub setupstring {
  my @rows;
  for my $dow (0 .. 6) {
    push @rows, "Ant $dow", "Psalm $dow";
  }
  return { Completorium => join("\n", @rows) };
}

sub chompd { return $_[0]; }
sub setbuild { }
sub setcomment { }
sub columnsel { return 1; }
sub gettempora { return ''; }

do "$FindBin::Bin/../web/cgi-bin/horas/specials/psalmi.pl" or die $@ || $!;

# Saturday First Vespers of Sunday: even if the office's rule requests
# Sunday psalmody, Compline remains the Saturday Compline (1960 Rubrics 166b).
$version = 'Rubrics 1960';
$hora = 'Completorium';
$dayofweek = 6;
$vespera = 1;
$winner = 'Tempora';
$rule = 'Psalmi Dominica';
$communerule = '';
$rank = 5;
$laudes = 0;
$day = 5;
$year = 2026;
$label = '';
@dayname = ('', '');
%winner = (
  Rank => 'Dominica',
  Rule => '',
  'Ant Completorium1' => '',
);
%winner2 = ();
my $saturday = psalmi_minor('Latin');
ok($saturday->[0] =~ /Psalm 6/, 'Saturday First Vespers retains Saturday Compline psalms');

# Compline after First Vespers of a 1st-class feast is of Sunday (Rubrics 167b).
$winner = 'Sancti/01-01';
$rule = 'Psalmi Dominica';
$rank = 6;
%winner = (
  Rank => 'Festum;;Duplex I classis;;6',
  Rule => '',
  'Ant Completorium1' => '',
);
my $feast = psalmi_minor('Latin');
ok($feast->[0] =~ /Psalm 0/, 'First Vespers of a 1st-class feast uses Sunday Compline psalms');

# Sunday after Second Vespers continues to use the Sunday Compline psalmody.
$dayofweek = 0;
$vespera = 3;
$winner = 'Sancti';
$rule = '';
$rank = 6;
%winner = (
  Rank => 'Dominica',
  Rule => '',
  'Ant Completorium3' => '',
);
my $sunday = psalmi_minor('Latin');
ok($sunday->[0] =~ /Psalm 0/, 'Sunday Compline uses Sunday psalms');
