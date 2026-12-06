use Test::More;
use FindBin qw($Bin);
# Isolate concurrence from the data-loading occurrence routine.
open my $fh, '<', "$Bin/../web/cgi-bin/horas/horascommon.pl" or die $!;
my $source = do { local $/; <$fh> };
my ($function) = $source =~ /(sub concurrence \{.*?)(?=^#\*\*\* extract_common)/ms;
die 'Cannot locate concurrence' unless $function;
eval $function;
die $@ if $@;
sub occurrence {
 my ($d,$m,$y,$v,$di,$next)=@_;
 my ($r,$name,$sanct,$rule)=@{$case[$next]};
 $rank=$r; $winner=($sanct?'Sancti':'Tempora')."/".($next?'next':'today');
 $sanctoraloffice=$sanct;
 my @r=($name,'Duplex',$r);
 my %h=(Rank=>join(';;',@r),Rule=>$rule||'');
 @srank=$sanct?@r:(); @trank=$sanct?():@r;
 %saint=$sanct?%h:(); %tempora=$sanct?():%h;
 $sname=$sanct?$winner:''; $tname=$sanct?'':$winner;
 $dayofweek=6; @commemoentries=(); $commemoratio=''; $comrank=0;
 $commune=''; $communetype=''; $weekname='Adv3';
 if($next){@tomorrowname=('Adv3',$name,'')}else{@dayname=('Adv2',$name,'')}
}
sub run_case {
 my ($label,$today,$next,$want,$comm,$version)=@_;
 @case=($today,$next); $hora='Vespera';
 concurrence(12,12,2026,$version||'Rubrics 1960','Sacramento');
 is($winner,$want,"$label winner");
 is($commemoratio||'',$comm,"$label commemoration");
}
run_case('first class vs Advent Sunday',[6,'Guadalupe',1],[6.01,'Dominica III Adventus',0],'Sancti/today','Tempora/next');
run_case('equal numerical rank',[6,'Festum A',1],[6,'Festum B',1],'Sancti/today','Sancti/next');
run_case('first vs second Sunday',[6,'Festum A',1],[5,'Dominica',0],'Sancti/today','Tempora/next');
run_case('second vs first Sunday',[5,'Festum A',1],[6.01,'Dominica III Adventus',0],'Tempora/next','');
run_case('ordinary feria vs Sunday',[1,'Feria',0],[6.01,'Dominica III Adventus',0],'Tempora/next','');
run_case('first vs higher non Sunday',[6,'Festum A',1],[6.5,'Festum B',1],'Sancti/next','Sancti/today');
done_testing;
