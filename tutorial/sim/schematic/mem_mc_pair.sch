v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
N 340 200 380 200 {lab=TP}
N 340 320 380 320 {lab=TP}
N 180 200 220 200 {lab=BP}
N 180 320 220 320 {lab=BP}
N 500 230 500 200 {lab=TP}
N 500 290 500 320 {lab=0}
N 60 230 60 200 {lab=BP}
N 60 290 60 320 {lab=0}
C {../../../cells/MEM/symbol/mem.sym} 240 200 0 0 {name=x1 Ron=\{RonMC1\} Roff=\{RoffMC1\} Vset=\{Vset\} Vreset=\{Vreset\} Ton=\{Ton\} Toff=\{Toff\} InitialState=0.5 Temperature=\{Temperature\} Area=1.0}
C {../../../cells/MEM/symbol/mem.sym} 240 320 0 0 {name=x2 Ron=\{RonMC2\} Roff=\{RoffMC2\} Vset=\{Vset\} Vreset=\{Vreset\} Ton=\{Ton\} Toff=\{Toff\} InitialState=0.5 Temperature=\{Temperature\} Area=1.0}
C {lab_generic.sym} 380 200 0 0 {name=l1 lab=TP}
C {lab_generic.sym} 380 320 0 0 {name=l1b lab=TP}
C {lab_generic.sym} 180 200 0 1 {name=l2 lab=BP}
C {lab_generic.sym} 180 320 0 1 {name=l2b lab=BP}
C {devices/vsource.sym} 500 260 0 0 {name=VTP value=0.5}
C {lab_generic.sym} 500 200 0 0 {name=l3 lab=TP}
C {lab_generic.sym} 500 320 0 0 {name=l4 lab=0}
C {devices/vsource.sym} 60 260 0 0 {name=VBP value=0}
C {lab_generic.sym} 60 200 0 0 {name=l5 lab=BP}
C {lab_generic.sym} 60 320 0 0 {name=l6 lab=0}
C {devices/code_shown.sym} 0 -80 0 0 {name=NGSPICE only_toplevel=true
value="
.include /foss/designs/openmempdk/models/tt/mem.spice
.include /foss/designs/openmempdk/models/mem.spice
.include /foss/designs/openmempdk/cells/MEM/spice/mem.spice
* Real MEMPAR-shaped topology built directly in SPICE (x1/x2 share both
* TP and BP, matching cells/MEMPAR/layout/mempar.mag's own TE-TE/BE-BE
* tie). Two independent .param pairs (not one shared pair) -- x1/x2 must
* each draw its own value; a single shared .param would give both
* instances the exact same value every trial, not real mismatch.
* Same 5% relative sigma / real agauss() formula as mem_mc_single.sch.
.param SigmaRonAbs = \{3*0.05*Ron\}
.param SigmaRoffAbs = \{3*0.05*Roff\}
.param RonMC1 = \{agauss(Ron,SigmaRonAbs,3)\}
.param RoffMC1 = \{agauss(Roff,SigmaRoffAbs,3)\}
.param RonMC2 = \{agauss(Ron,SigmaRonAbs,3)\}
.param RoffMC2 = \{agauss(Roff,SigmaRoffAbs,3)\}
.control
shell rm -f /foss/designs/openmempdk/tutorial/sim/mem_mc_pair.txt
setseed 30260812
reset
let ntrials = 150
let run = 0
dowhile run < ntrials
  tran 1n 5n uic
  echo $&@vtp[i] >> /foss/designs/openmempdk/tutorial/sim/mem_mc_pair.txt
  let run = run + 1
  reset
end
.endc
"}
