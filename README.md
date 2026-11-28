# tc-phase1-netpyne

Phase 1 of a core/matrix thalamocortical model: four single cells, the checks they must pass, and the same cells run in the NetPyNE GUI.

## Content

Four cell types, built in NEURON and written as NetPyNE `cellParams` in `cells.py`:

| Cell | Region | Compartments | Main currents | Why it is here |
|---|---|---|---|---|
| PT | cortex (L5B, pyramidal tract) | soma, basal, apical trunk, apical tuft | Na, K, Ih; tuft Ca hot zone (HVA Ca, T-type Ca, SK) | target of matrix input; BAC firing |
| IT | cortex (intratelencephalic pyramid) | soma + dendrite | Na, K, M | main excitatory cell; target of core input |
| PV | cortex | soma | Na, K (fast spiking) | fast inhibition |
| TC | thalamus (relay) | soma | Na, K, T-type Ca, Ih | one model for core and matrix |

The PT cell follows the Larkum et al. (1999) BAC protocol [6], with HVA and T-type Ca in the tuft as in Hay et al. (2011) [8]. The TC cell follows Destexhe et al. (1998) [1]. The channels are in `mod/`, and each file names its source.

The cells are tested in two ways:

1. **The gate** (`phase1_gate.py`) puts each cell under current clamp and runs 16 checks:
   - all cells: resting Vm and input resistance in range
   - IT adapts, PV does not
   - PT still fires at the end of a 0.4 nA, 500 ms step (no depolarization block)
   - PT BAC firing: a 5 ms soma pulse alone gives 1 spike, a tuft EPSC alone gives none, both together 5 ms apart give 3 or more spikes and a tuft Ca spike longer than 10 ms
   - TC bursts from -75 mV and fires tonically from -58 mV
2. **The GUI run** (`gui/phase1_net.py`) rebuilds the same protocols as one NetPyNE model, one cell per protocol, so they can be imported, run and plotted in NetPyNE-UI. The GUI only offers plain stimuli, so the TC holding currents are taken from the gate, and the tuft EPSC is an Exp2Syn with the gate's time constants and a 1000 mV reversal, which makes it act like the injected current the gate uses.

```
tc-phase1-netpyne/
├── cells.py                    the 4 cells
├── phase1_gate.py              current clamp protocols and the 16 checks
├── run.sh                      compiles mod/ and runs the gate
├── requirements.txt
├── mod/                        ion channels (NMODL)
├── gui/
│   ├── setup_netpyne_ui_mac.sh installs NetPyNE-UI on macOS
│   ├── phase1_net.py           the model to import in the GUI
│   └── phase1_gui_figure.py    runs the GUI model without the GUI, draws the figure
└── results/
    ├── phase1_gate.json/.log/.png
    └── gui/phase1_gui_summary.png, phase1_gui_values.json
```

## How to run

### 1. The gate

Needs Python 3.10 or newer and a C compiler for `nrnivmodl` (on macOS: `xcode-select --install`).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./run.sh
```

It compiles `mod/` on the first run, takes about 15 s, and ends with `16/16 checks passed`. The numbers go to `results/phase1_gate.json` and the PT figure to `results/phase1_gate.png`.

### 2. The GUI run (macOS)

NetPyNE-UI needs Python 3.7, NEURON 8.2.6 and Node 14. The setup script installs all of it. Run it from the folder that holds this repo, so NetPyNE-UI is cloned next to it:

```bash
cd ..
bash tc-phase1-netpyne/gui/setup_netpyne_ui_mac.sh
ln -s "$(pwd)/tc-phase1-netpyne" NetPyNE-UI/workspace/tc-phase1-netpyne
./NetPyNE-UI/start_netpyne_ui.sh
```

The first run asks for your password to install Python and takes a while. Then open http://localhost:8081 and:

1. File > Import > From python
2. NetParams file and SimConfig file: `tc-phase1-netpyne/gui/phase1_net.py`
3. Path to mod files: `tc-phase1-netpyne/mod`, and tick "Compile mod files"
4. Import, then Create and Simulate
5. Open "Cell traces" in the left bar. It shows the PT tuft voltage for the three BAC conditions.

To get the summary figure and numbers without clicking, use the NetPyNE-UI Python:

```bash
NetPyNE-UI/npenv/bin/python tc-phase1-netpyne/gui/phase1_gui_figure.py
```

This writes `results/gui/phase1_gui_summary.png` and `results/gui/phase1_gui_values.json`.

## Context

The thalamus helps set how the cortex balances segregated processing (local, specialised) against integrated processing (brain-wide) [5, 7]. Thalamic relay cells fall along a gradient between two types:

- **core** (PVALB-rich): projects focally to the middle layers of one cortical area
- **matrix** (CALB1-rich): projects diffusely to layer 1 and to the apical tufts of L5 PT neurons across many areas [2, 3]

Matrix input that arrives together with somatic spiking can trigger dendritic Ca bursts in PT cells, which makes the matrix pathway a candidate substrate for integrated cortical dynamics [4, 7].

The thesis asks whether raising the matrix share of thalamic drive shifts the cortex from segregation toward integration. The model is built in three gated phases: single cells (this repo), a thalamocortical microcircuit, and a 16-area network sweep. Phase 1 makes sure each cell behaves like its biological counterpart before any synapses are added. BAC firing in the PT cell matters most, since it is how matrix input is expected to act.

## Conclusion

All 16 gate checks pass.

| Cell | Vrest (mV) | Rin (MΩ) | Sag | Rheobase (nA) | AP peak (mV) | Half-width (ms) | AHP (mV) | Adaptation | Rate at 0.6 nA (Hz) | Cell-specific result | Checks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| IT | -70.9 | 200 | 0.01 | 0.15 | 37.0 | 0.60 | 13.9 | 3.3 | 250 | adapting | 3/3 |
| PT | -71.2 | 64 | 0.15 | 0.30 | 33.0 | 0.68 | 11.5 | 1.2 | 214 | fires to the end of the 0.4 nA step; BAC 1 / 0 / 5 spikes (soma / tuft / both), tuft Ca spike 11.3 ms | 6/6 |
| PV | -70.0 | 173 | 0.00 | 0.10 | 42.6 | 0.45 | 36.2 | 1.0 | 246 | no adaptation | 3/3 |
| TC | -61.7 | 61 | 0.49 | 0.20 | 48.4 | 0.62 | 34.2 | 1.0 | 62 | burst ISI 3.4 ms (5 spikes), tonic ISI 21 ms | 4/4 |

Sag is (V_ss - V_min) / (V_rest - V_min) for a -0.05 nA step. Adaptation is last ISI / first ISI at the first step with at least 4 spikes.

![PT BAC firing](results/phase1_gate.png)

Neither input alone makes a burst. Together they give a tuft Ca plateau of about 30 ms and 5 somatic spikes.

The GUI run, on the older NEURON 8.2.6 and NetPyNE 1.0.6, gives the same behaviour:

| Measure | GUI run | Gate |
|---|---|---|
| BAC spikes, soma / tuft / both | 1 / 0 / 5 | 1 / 0 / 5 |
| Tuft time above -20 mV, paired (ms) | 11.2 | 11.3 |
| TC burst, first ISI (ms) | 2.95 | 3.37 |
| TC tonic, first ISI (ms) | 21.3 | 21.1 |
| IT / PV adaptation | 3.08 / 0.99 | 3.29 / 1.00 |
| PT, last spike to step end (ms) | 0.8 | 3.5 |

The adaptation values are measured at 0.3 nA in the GUI run and at the first step with 4 or more spikes in the gate, so they are close but not the same measurement.

![GUI run](results/gui/phase1_gui_summary.png)

### Limitations

- Max rates at 0.6 nA are high for the pyramidal cells (210-250 Hz). In the Phase 2 circuit the cells fire far below this.
- The BAC window is narrow: it worked with a 0.8-1.0 nA soma pulse and failed at 1.2 nA. The gate tests one point.
- Acceptance windows are broad physiological ranges, not fits to recordings.
- Morphology is reduced to 1-4 compartments.
- Core and matrix TC cells are identical at this stage.
- CT, SOM, VIP and TRN cells are left out of the base set.

All three phases are in [thalamocortical-modeling-and-brain-dynamics](https://github.com/sanjanasinghx/thalamocortical-modeling-and-brain-dynamics).

## References

1. Destexhe, A., Contreras, D., & Steriade, M. (1998). Mechanisms underlying the synchronizing action of corticothalamic feedback through inhibition of thalamic relay cells. *Journal of Neurophysiology*, 79(2), 999-1016.
2. Jones, E. G. (2001). The thalamic matrix and thalamocortical synchrony. *Trends in Neurosciences*, 24(10), 595-601.
3. Müller, E. J., et al. (2020). Core and matrix thalamic sub-populations relate to spatio-temporal cortical connectivity gradients. *NeuroImage*, 222, 117224.
4. Munn, B. R., et al. (2023). A thalamocortical substrate for integrated information via critical synchronous bursting. *PNAS*, 120(46), e2308670120.
5. Shine, J. M. (2021). The thalamus integrates the macrosystems of the brain to facilitate complex, adaptive brain network dynamics. *Progress in Neurobiology*, 199, 101951.
6. Larkum, M. E., Zhu, J. J., & Sakmann, B. (1999). A new cellular mechanism for coupling inputs arriving at different cortical layers. *Nature*, 398, 338-341.
7. Shine, J. M., Lewis, L. D., Garrett, D. D., & Hwang, K. (2023). The impact of the human thalamus on brain-wide information processing. *Nature Reviews Neuroscience*, 24(7), 416-430.
8. Hay, E., Hill, S., Schürmann, F., Markram, H., & Segev, I. (2011). Models of neocortical layer 5b pyramidal cells capturing a wide range of dendritic and perisomatic active properties. *PLoS Computational Biology*, 7(7), e1002107.
