"""
runs gui/phase1_net.py without the GUI and draws the summary figure.
use the NetPyNE-UI python so the numbers match the GUI run:
  NetPyNE-UI/npenv/bin/python gui/phase1_gui_figure.py
writes results/gui/phase1_gui_summary.png and results/gui/phase1_gui_values.json
"""
import json
import os
import subprocess
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'results', 'gui')
os.makedirs(OUT, exist_ok=True)

# compile the channels for this python's architecture if not there yet
# (the NetPyNE-UI python is x86_64 even on apple silicon)
import platform
ARCH = platform.machine()
MOD = os.path.join(ROOT, 'mod')
if not os.path.isdir(os.path.join(MOD, ARCH)):
    nrnivmodl = os.path.join(os.path.dirname(sys.executable), 'nrnivmodl')   # this env's, not one on PATH
    cmd = ['arch', '-' + ARCH, nrnivmodl] if sys.platform == 'darwin' else [nrnivmodl]
    subprocess.check_call(cmd, cwd=MOD, stdout=subprocess.DEVNULL)

import neuron
if not neuron.load_mechanisms(MOD):
    sys.exit('could not load the compiled channels in mod/' + ARCH)
from netpyne import sim
sys.path.insert(0, os.path.join(ROOT, 'gui'))
import phase1_net as m

m.simConfig.analysis = {}
sim.createSimulateAnalyze(netParams=m.netParams, simConfig=m.simConfig)

gate = json.load(open(os.path.join(ROOT, 'results', 'phase1_gate.json')))
G_BAC = gate['PT']['BAC']
G_TC = gate['TC']['modes']
G_PT_LAST = [c['value'] for c in gate['_checks'] if c['cell'] == 'PT' and c['check'].startswith('sustained')][0]

D = sim.allSimData; t = np.array(D['t'])
gid = {c.tags['pop']: c.gid for c in sim.net.cells}
V = lambda p, tr='V_soma': np.array(D[tr]['cell_%d' % gid[p]])
def spk(v, lo=0, hi=1e9):
    s = t[np.where((v[:-1] < -10) & (v[1:] >= -10))[0]]; return s[(s >= lo) & (s < hi)]
C1, C2, C3 = '#2a78d6', '#eb6834', '#1baf7a'
INK, MUTED, GRID = '#1f1f1e', '#6b6a63', '#e6e5e0'
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': MUTED, 'axes.labelcolor': INK, 'xtick.color': MUTED,
                     'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'lines.linewidth': 1.2})
fig, ax = plt.subplots(2, 3, figsize=(15, 8.2))
def win(a, lo, hi):
    return (t >= lo) & (t <= hi)
# A/B BAC
w = win(None, 590, 680)
for k, (tr, title) in enumerate([('V_soma', 'A  PT BAC firing, soma Vm'), ('V_tuft', 'B  PT BAC firing, tuft Vm (apic_tuft 0.3)')]):
    a = ax[0, k]
    for p, c, lab in [('PT_soma', C1, 'soma pulse only'), ('PT_tuft', C2, 'tuft EPSC only'), ('PT_both', C3, 'both, 5 ms apart')]:
        a.plot(t[w], V(p, tr)[w], color=c, label=lab, zorder=3 if p == 'PT_both' else 2)
    a.set_title(title, loc='left', color=INK, fontsize=10); a.set_xlabel('time (ms)'); a.set_ylabel('Vm (mV)')
    a.legend(frameon=False, fontsize=8, loc='upper right')
# C TC modes
a = ax[0, 2]; w = win(None, 480, 720)
a.plot(t[w], V('TC_burst')[w], color=C1, label='held at -75 mV: burst')
a.plot(t[w], V('TC_tonic')[w], color=C2, label='held at -58 mV: tonic')
a.axvspan(500, 700, color=GRID, alpha=0.6, lw=0, zorder=0); a.text(502, -95, '0.2 nA step', color=MUTED, fontsize=8)
a.set_title('C  TC relay cell: burst vs tonic mode', loc='left', color=INK, fontsize=10)
a.set_xlabel('time (ms)'); a.set_ylabel('Vm (mV)'); a.legend(frameon=False, fontsize=8, loc='upper right'); a.set_ylim(-100, 75)
# D IT vs PV instantaneous rate
a = ax[1, 0]
for p, c, lab in [('IT_step', C1, 'IT (regular spiking, M current)'), ('PV_step', C2, 'PV (fast spiking)')]:
    s = spk(V(p), 200, 700); a.plot(s[1:], 1000 / np.diff(s), 'o-', color=c, ms=3.5, lw=1, label=lab)
a.set_title('D  Adaptation during a 0.3 nA step', loc='left', color=INK, fontsize=10)
a.set_xlabel('time (ms)'); a.set_ylabel('instantaneous rate (Hz)'); a.set_ylim(bottom=0); a.legend(frameon=False, fontsize=8)
# E PT sustained
a = ax[1, 1]; w = win(None, 150, 750)
a.plot(t[w], V('PT_step')[w], color=C1, lw=0.6)
a.set_title('E  PT: 0.4 nA step, no depolarization block', loc='left', color=INK, fontsize=10)
a.set_xlabel('time (ms)'); a.set_ylabel('Vm (mV)')
# F table: GUI vs gate
sb, st = spk(V('TC_burst'), 500, 700), spk(V('TC_tonic'), 500, 700)
vt = V('PT_both', 'V_tuft')
itS, pvS, ptS = spk(V('IT_step'), 200, 700), spk(V('PV_step'), 200, 700), spk(V('PT_step'), 200, 700)
isi = lambda s: np.diff(s)
rows = [
 ('BAC soma only: spikes', len(spk(V('PT_soma'), 595)), str(G_BAC['soma']['n_soma_spikes'])),
 ('BAC tuft only: spikes', len(spk(V('PT_tuft'), 595)), str(G_BAC['tuft']['n_soma_spikes'])),
 ('BAC paired: spikes', len(spk(V('PT_both'), 595)), str(G_BAC['both']['n_soma_spikes'])),
 ('BAC tuft Ca >-20 mV (ms)', '%.1f' % (((vt > -20) & (t > 595)).sum() * 0.025), '%.1f' % G_BAC['both']['tuft_ms_above_m20']),
 ('TC burst 1st ISI (ms)', '%.2f' % isi(sb)[0], '%.2f' % G_TC['burst']['first_isi_ms']),
 ('TC tonic 1st ISI (ms)', '%.1f' % isi(st)[0], '%.1f' % G_TC['tonic']['first_isi_ms']),
 ('IT adaptation (last/first ISI)', '%.2f' % (isi(itS)[-1] / isi(itS)[0]), '%.2f*' % gate['IT']['adaptation_ratio']),
 ('PV adaptation (last/first ISI)', '%.2f' % (isi(pvS)[-1] / isi(pvS)[0]), '%.2f*' % gate['PV']['adaptation_ratio']),
 ('PT: last spike to step end (ms)', '%.1f' % (700 - ptS[-1]), '%.1f' % (600 - G_PT_LAST)),
]
a = ax[1, 2]; a.axis('off')
tb = a.table(cellText=[[r[0], str(r[1]), r[2]] for r in rows], colLabels=['measure', 'GUI run', 'gate'],
             loc='center', cellLoc='left', colWidths=[0.62, 0.19, 0.19])
tb.auto_set_font_size(False); tb.set_fontsize(8.5); tb.scale(1, 1.45)
for (r, c), cell in tb.get_celld().items():
    cell.set_edgecolor(GRID); cell.get_text().set_color(INK)
    if r == 0: cell.get_text().set_weight('bold')
a.set_title('F  GUI run vs phase1_gate.py', loc='left', color=INK, fontsize=10)
a.text(0, -0.02, '* gate value is at the first step with >= 4 spikes; GUI value at 0.3 nA', transform=a.transAxes, fontsize=7.5, color=MUTED)
fig.suptitle('phase 1 cells run as the NetPyNE-UI model  (NEURON %s, NetPyNE %s, 36 C)' % (neuron.__version__, __import__('netpyne').__version__), x=0.01, ha='left', fontsize=12, color=INK)
plt.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(OUT + '/phase1_gui_summary.png', dpi=160, facecolor='white')
json.dump({r[0]: [str(r[1]), r[2]] for r in rows}, open(OUT + '/phase1_gui_values.json', 'w'), indent=1)
for r in rows:
    print('%-36s %8s %8s' % r)
print('saved', os.path.join(OUT, 'phase1_gui_summary.png'))
