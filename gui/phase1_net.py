"""
phase 1 cells as one NetPyNE model for NetPyNE-UI (File > Import > From python).

one cell per protocol, all in a single 1000 ms run:
  IT_step, PV_step   0.3 nA step, 200-700 ms
  PT_step            0.4 nA step, 200-700 ms
  TC_burst           held at -75 mV, 0.2 nA step at 500 ms
  TC_tonic           held at -58 mV, 0.2 nA step at 500 ms
  PT_soma            1.0 nA, 5 ms pulse into the soma at 600 ms
  PT_tuft            EPSC into apic_tuft(0.3) at 605 ms
  PT_both            both

holding currents are the ones phase1_gate.py finds by bisection.
the gate plays a double exponential current (tau 0.5/5 ms, 0.8 nA peak) into
the tuft. the GUI has no way to play a waveform, so here it is an Exp2Syn with
the same taus and a reversal of 1000 mV: the driving force barely changes, so
it behaves like a current. peak g = 0.8 nA / ~1070 mV.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from netpyne import specs
from cells import all_cell_params

netParams = specs.NetParams()
simConfig = specs.SimConfig()

for name, cp in all_cell_params().items():
    netParams.cellParams[name] = cp

POPS = {'IT_step': 'IT', 'PV_step': 'PV', 'PT_step': 'PT',
        'TC_burst': 'TC', 'TC_tonic': 'TC',
        'PT_soma': 'PT', 'PT_tuft': 'PT', 'PT_both': 'PT'}
for pop, ct in POPS.items():
    netParams.popParams[pop] = {'cellType': ct, 'numCells': 1}


def iclamp(label, pops, amp, delay, dur, sec='soma', loc=0.5):
    netParams.stimSourceParams[label] = {'type': 'IClamp', 'amp': amp, 'del': delay, 'dur': dur}
    netParams.stimTargetParams[label + '->' + '_'.join(pops)] = {
        'source': label, 'conds': {'pop': pops}, 'sec': sec, 'loc': loc}


iclamp('step_0.3nA', ['IT_step', 'PV_step'], 0.3, 200, 500)
iclamp('step_0.4nA', ['PT_step'], 0.4, 200, 500)

HOLD_BURST, HOLD_TONIC = -0.1661, 0.2299   # nA, from results/phase1_gate.json
iclamp('hold_-75mV', ['TC_burst'], HOLD_BURST, 0, 1000)
iclamp('hold_-58mV', ['TC_tonic'], HOLD_TONIC, 0, 1000)
iclamp('TC_step_0.2nA', ['TC_burst', 'TC_tonic'], 0.2, 500, 200)

iclamp('BAC_soma_pulse', ['PT_soma', 'PT_both'], 1.0, 600, 5)

netParams.synMechParams['tuftEPSC'] = {'mod': 'Exp2Syn', 'tau1': 0.5, 'tau2': 5.0, 'e': 1000.0}
netParams.stimSourceParams['BAC_tuft_input'] = {'type': 'NetStim', 'start': 604, 'number': 1,
                                                'interval': 1e9, 'noise': 0}
netParams.stimTargetParams['BAC_tuft_input->PT_tuft_PT_both'] = {
    'source': 'BAC_tuft_input', 'conds': {'pop': ['PT_tuft', 'PT_both']},
    'sec': 'apic_tuft', 'loc': 0.3, 'synMech': 'tuftEPSC',
    'weight': 0.8 / 1070.0, 'delay': 1.0}   # onset 605 ms, 5 ms after the soma pulse

simConfig.duration = 1000
simConfig.dt = 0.025
simConfig.hParams = {'celsius': 36, 'v_init': -70}
simConfig.verbose = False
simConfig.recordStep = 0.025
simConfig.recordCells = ['all']
simConfig.recordTraces = {
    'V_soma': {'sec': 'soma', 'loc': 0.5, 'var': 'v'},
    'V_tuft': {'sec': 'apic_tuft', 'loc': 0.3, 'var': 'v',
               'conds': {'pop': ['PT_soma', 'PT_tuft', 'PT_both', 'PT_step']}},
}
# the GUI's cell traces panel reads iplotTraces and shows one figure,
# so this opens on the BAC tuft view
simConfig.analysis['iplotTraces'] = {'include': ['PT_soma', 'PT_tuft', 'PT_both'], 'oneFigPer': 'trace',
                                     'overlay': True, 'timeRange': [590, 680]}
