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
C {../../../cells/MEM/symbol/mem.sym} 240 260 0 0 {name=x1 Ron=\{Ron\} Roff=\{Roff\} Vset=\{Vset\} Vreset=\{Vreset\} Ton=\{Ton\} Toff=\{Toff\} InitialState=0.5 Temperature=\{Temperature\} Area=1.0}
C {lab_generic.sym} 380 260 0 0 {name=l1 lab=TE}
C {lab_generic.sym} 180 260 0 1 {name=l2 lab=BE}
C {devices/vsource.sym} 500 260 0 0 {name=VTE value="SIN(0 1.5 1Meg)"}
C {lab_generic.sym} 500 200 0 0 {name=l3 lab=TE}
C {lab_generic.sym} 500 320 0 0 {name=l4 lab=0}
C {devices/vsource.sym} 60 260 0 0 {name=VBE value=0}
C {lab_generic.sym} 60 200 0 0 {name=l5 lab=BE}
C {lab_generic.sym} 60 320 0 0 {name=l6 lab=0}
C {devices/code_shown.sym} 0 -80 0 0 {name=NGSPICE only_toplevel=true
value="
.include /foss/designs/openmempdk/models/ss/mem.spice
.include /foss/designs/openmempdk/models/mem.spice
.include /foss/designs/openmempdk/cells/MEM/spice/mem.spice
.control
tran 2n 2000n uic
let ix = -i(vte)
wrdata /foss/designs/openmempdk/tutorial/sim/mem_corner_ss_xschem.txt v(te) ix
.endc
"}
