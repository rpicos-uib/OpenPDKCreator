v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
N 340 260 380 260 {lab=TE}
N 180 260 220 260 {lab=BE}
N 500 230 500 200 {lab=TE}
N 500 290 500 320 {lab=0}
N 60 230 60 200 {lab=BE}
N 60 290 60 320 {lab=0}
C {../../../cells/MEM/symbol/mem.sym} 240 260 0 0 {name=x1 Ron=\{RonMC\} Roff=\{RoffMC\} Vset=\{Vset\} Vreset=\{Vreset\} Ton=\{Ton\} Toff=\{Toff\} InitialState=0.5 Temperature=\{Temperature\} Area=1.0}
C {lab_generic.sym} 380 260 0 0 {name=l1 lab=TE}
C {lab_generic.sym} 180 260 0 1 {name=l2 lab=BE}
C {devices/vsource.sym} 500 260 0 0 {name=VTE value=0.5}
C {lab_generic.sym} 500 200 0 0 {name=l3 lab=TE}
C {lab_generic.sym} 500 320 0 0 {name=l4 lab=0}
C {devices/vsource.sym} 60 260 0 0 {name=VBE value=0}
C {lab_generic.sym} 60 200 0 0 {name=l5 lab=BE}
C {lab_generic.sym} 60 320 0 0 {name=l6 lab=0}
C {devices/code_shown.sym} 0 -80 0 0 {name=NGSPICE only_toplevel=true
value="
.include /foss/designs/openmempdk/models/tt/mem.spice
.include /foss/designs/openmempdk/models/mem.spice
.include /foss/designs/openmempdk/cells/MEM/spice/mem.spice
* Real ngspice Monte Carlo idiom (StefanSchippers/xschem_sky130's own
* sky130_tests/sky130_mismatch.sch: setseed once, dowhile/op-or-tran/
* reset, accumulate). agauss(mean,deviation,num_sigma)'s real, verified
* formula in this ngspice-46 build is true_std = deviation/num_sigma
* -- so a genuine 5% relative sigma needs deviation = num_sigma * 0.05
* * nominal, i.e. 3*0.05*Ron below, not 0.05*Ron.
.param SigmaRonAbs = \{3*0.05*Ron\}
.param SigmaRoffAbs = \{3*0.05*Roff\}
.param RonMC = \{agauss(Ron,SigmaRonAbs,3)\}
.param RoffMC = \{agauss(Roff,SigmaRoffAbs,3)\}
.control
shell rm -f /foss/designs/openmempdk/tutorial/sim/mem_mc_single.txt
setseed 20260812
reset
let ntrials = 300
let run = 0
dowhile run < ntrials
  tran 1n 5n uic
  echo $&@vte[i] >> /foss/designs/openmempdk/tutorial/sim/mem_mc_single.txt
  let run = run + 1
  reset
end
.endc
"}
