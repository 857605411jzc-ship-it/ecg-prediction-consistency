"""Restore the ECG prediction consistency tools in a new directory.

Run with Python 3.10 or later. No package installation or network access is
needed. The source files below are stored verbatim and checked before writing.
"""

import argparse
import hashlib
from pathlib import Path


def unpack(files, target):
    manifest = files['SHA256SUMS.txt'].splitlines()
    expected = {line[66:]: line[:64] for line in manifest}
    if set(files) != set(expected) | {'SHA256SUMS.txt'}:
        raise ValueError('Unexpected contents')
    for name, text in files.items():
        if not (target / name).resolve().is_relative_to(target):
            raise ValueError(name)
        if name in expected and hashlib.sha256(text.encode()).hexdigest() != expected[name]:
            raise ValueError('Checksum mismatch for ' + name)
    target.mkdir(parents=True, exist_ok=False)
    for name, text in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(text.encode())
    print(f'Wrote {len(files)} files to {target}')


SOURCES = {
    '.gitattributes': r'''* text=auto eol=lf
''',
    '.gitignore': r'''__pycache__/
*.pyc
*.pkl
*.npy
*.npz
*.pt
*.pth
*.dat
*.hea
*.onnx
*.safetensors
*.zip
*.whl
.env
figures/output/
cohort/models/src/
cohort/models/synthetic_check.json
validation/ort/
validation/gpu/
validation/parts/
comparison/dependencies/
comparison/model_source/
survival_example/source_cache/
''',
    '.zenodo.json': r'''{
  "title": "ECG prediction consistency checks",
  "upload_type": "software",
  "description": "Python and R tools for comparing ECG predictions across batch sizes, recording order and processing conditions. Includes synthetic checks for record identity and decision thresholds. Clinical data and model weights are not included.",
  "creators": [
    {
      "name": "857605411jzc-ship-it"
    }
  ],
  "license": "MIT",
  "keywords": [
    "electrocardiography",
    "reproducibility",
    "signal processing"
  ]
}
''',
    'LICENSE': r'''MIT License

Copyright (c) 2026 857605411jzc-ship-it

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
''',
    'METHODS.md': r'''# Analysis map

## Definitions

The reference result is the score from the original batching procedure. A change in decision is a disagreement with that reference for the same recording at the same clinical threshold. A new error requires an observed diagnosis and a correct reference decision. Net extra errors equal the newly incorrect classifications minus those corrected. No individual change is a clinical outcome caused by the software.

For the US low ejection fraction task, the threshold is 0.197. A reference interval entirely at or below 40% is positive. An interval entirely above 40% is negative. An interval spanning 40% contributes to technical comparisons only. The screening set has 24,941 people, including 24,334 with classifiable ejection fraction. The clinical holdout contains 22,452 people and 21,910 classifiable results. The reference-size experiment has its own split.

Public ECG labels and the echocardiographic endpoint are distinct. The supervised model has 77 diagnostic columns. Read the WCR dictionary and column order independently. Compare the two models only on corresponding outputs. Count a record once if any eligible output changes. Keep this measure distinct from an output-specific change rate.

## Where each result comes from

| Comparison | Calculation | Local result or check |
| --- | --- | --- |
| Cohort selection and signal quality | `cohort/clinical_records.py`, `cohort/cohort.py`, `cohort/signals.py` and `cohort/streamqc.py` | Manifest, file integrity, signal quality and first-screen ordering |
| Original batch, smaller batches and individual ECGs | `validation/baseline.py` and `screening/performance.py` | Aligned score series and full-screen discrimination, calibration and decision counts |
| Independent comparator | `screening/screening_io.py`, `validation/heads_mini.py` and `validation/head_metrics.py` | `task_metrics.json` includes the numerical and eligibility checks |
| Companion exchange and fixed controls | `diagnoses/companion_batches.py`, `diagnoses/companion_limit.py` and `diagnoses/composition.py` | `companion_changes.json` compares matched targets at each batch size |
| Spectral components | `screening/factorial.py` and `comparison/components.py` | `classification.json` and the three public amplitude comparisons |
| Geography, reference sizes and fixed preprocessing | `validation/reference_sets.py`, `validation/execute.py` and `validation/site_metrics.py` | `site_technical.json`, `reference_sizes.json` and `transfer_matrix.json` |
| Paired accuracy and clinical utility | `validation/stats_inference.py` and `validation/margins.py` | `stats_primary.npz`, `stats_transfer.npz` and `paired_limits.json` |
| Alternative filters and local threshold adjustment | `diagnoses/preprocessing.py`, `diagnoses/transfer.py` and `diagnoses/additional_tests.py` | `shifts.json`, `ablation.npz` and `alternative_results.npz` |
| Severity and observed events | `diagnoses/outcome.py` | `outcomes.json` uses endpoint-specific availability and timing |
| External labels and paired diagnostic comparisons | `diagnoses/l77_extract.py`, `diagnoses/l77_analysis.py` and `diagnoses/paired_full.py` | Site-specific label summaries and separate full-cohort comparisons |
| Diagnostic model comparison | `comparison/transformer.py`, `comparison/paired_diagnoses.py` and `comparison/verify_encoder.py` | Matched comparisons by site and numerical verification of the encoder |
| Conditional error rates | `comparison/groups.py` and `comparison/disparities.py` | Full and held-out equalized odds summaries, with simultaneous intervals for eligible contrasts |
| Published input-layout example | `survival_example/layout.R` and `survival_example/checks.py` | `survival_checks.json` and independent synthetic position checks |
| Source inspection | `repositories/verify_sources.py` | Pinned dates, digests and line ranges in `versions.json` |
| Local predeployment checks | `acceptance/acceptance.py` | Synthetic and adapter-based technical results plus clinical evidence review |

Intermediate files in the clinical ECG folder and the three working directories `validation_results`, `diagnosis_results` and `comparison_results` may include sensitive material. Treat every output as restricted until it has passed a disclosure review.

## Interpreting paired comparisons

All alternatives use the same targets as their paired reference. Clinical performance and reproducibility answer different questions. An invariant candidate can still change clinical accuracy relative to the historical reference. The primary relative margins are post hoc research criteria.

| Measure | Requirement on the two-sided 95% interval for candidate minus reference |
| --- | --- |
| Area under the receiver operating characteristic curve | Lower endpoint greater than −0.005 |
| Average precision | Lower endpoint greater than −0.005 |
| Sensitivity and specificity, individually | Lower endpoint greater than −0.005 |
| Total classification error | Upper endpoint less than 0.005 |
| Brier score | Upper endpoint less than 0.002 |
| Absolute calibration intercept and absolute deviation of the slope from one, individually | Upper endpoint less than 0.05 |

The stricter sensitivity analysis uses −0.002 for discrimination and 0.001 for total error. Avoid rounding before comparison. The code applies paired DeLong inference for discrimination, score intervals for paired binary rates and paired resampling for the remaining criteria. The clinical decision curves use true positives minus false positives weighted by the threshold odds. Values are expressed per 1,000 patients. The clinical scores and local preprocessing parameters stay fixed in the principal resampling analysis.

The US clinical reference has 2,489 records. The separate reference-size experiment uses 2,500 records per source and 22,441 US test recordings. It examines sizes 50, 100, 250, 500, 1,000 and 2,500. Use the dedicated index for this comparison. A stable local scalar by itself cannot establish clinical safety.

Evaluation limits, sample assignment keys and model thresholds are retained in the source. Changing a key changes the case mix. Do not use outcomes to alter batch order, choose a threshold or exclude inconvenient records.

''',
    'NOTICE.md': r'''# Sources and conditions of use

## Clinical records

MIMIC resources require the appropriate authorization and data use agreement through PhysioNet. Obtain each source independently. Follow the current terms on the source pages for access, analysis, acknowledgement and disclosure control.

* [MIMIC-IV, release 3.1](https://physionet.org/content/mimiciv/3.1/), Johnson and colleagues
* [MIMIC-IV-ED, release 2.2](https://physionet.org/content/mimic-iv-ed/2.2/), Johnson and colleagues
* [MIMIC-IV-ECG, release 1.0](https://physionet.org/content/mimic-iv-ecg/1.0/), Gow and colleagues
* [MIMIC-IV-Echo, release 1.0.1](https://physionet.org/content/mimic-iv-echo/1.0.1/)

## Public recordings and diagnoses

The public signal resources below carry the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/). Follow the source citation instructions for each collection. Processing includes selection, physical unit conversion, lead alignment, quality checks, duplicate removal, classification, label mapping and aggregation. No source recordings are distributed here.

* Wagner and colleagues, [PTB-XL, a large publicly available electrocardiography dataset, release 1.0.3](https://doi.org/10.13026/kfzx-aw45).
* Reyna and colleagues, [PhysioNet Challenge 2021, release 1.0.3](https://doi.org/10.13026/34va-7q14).
* Zheng and colleagues, [A large scale 12-lead electrocardiogram database for arrhythmia study, release 1.0.0](https://doi.org/10.13026/wgex-er52).

## Inference, examples and upstream code

* The signal-processing implementation follows the reviewed [DeepECG_Docker](https://github.com/HeartWise-AI/DeepECG_Docker) code and published thresholds. The reference neural networks and associated metadata are fetched from the pinned sources in `cohort/models/sources.json`, `validation/heads_fetch.py` and `comparison/weights.py`. The WCR implementation uses the pinned fairseq-signals source in `comparison/sources.py`.
* The tabular and waveform comparator uses [IntroECG](https://github.com/PierreElias/IntroECG) and its EchoNext-Mini artifacts. The source of the model class is checked before evaluation.
* The label crosswalk uses the [PhysioNet Challenge evaluation dictionary](https://github.com/physionetchallenges/evaluation-2021) and the published diagnosis output definitions. The mapping and source checks appear in `diagnoses/l77_analysis.py` and `comparison/paired_diagnoses.py`.
* The independent input-layout example follows [ECGSurvNet](https://github.com/Imshepherd/ECGSurvNet). The translation of its public prediction graph is checked against the original runtime. Findings apply only to those public files.
* `repositories/versions.json` records the reviewed source revisions, provider names, file checksums and line ranges. The unmerged proposal is recorded separately from the released code.

Third-party code, model weights and data remain subject to their respective licences and agreements. This package does not grant access to them. The MIT licence covers the original software only. Upstream licences and data agreements remain in force.

''',
    'README.md': r'''# ECG prediction consistency checks

This package tests whether the same electrocardiogram receives the same score and clinical decision when it is processed alone, in a different order or alongside different patients. It separates reproducibility of the deployed service from agreement with the original clinical reference.

## Start without clinical records

Use a fresh copy of the source. Before creating outputs, run `python -B -S verify_package.py`. The first two commands need only the Python standard library. Keep assertions enabled.

~~~sh
python -B -S acceptance/test_acceptance.py -v
python -B -S repositories/verify_sources.py
~~~

The first command runs ten synthetic tests. Its positive control uses three targets and 49 valid service calls. Expected results are `CLEAR` and `READY_FOR_REVIEW`. The second command checks a manifest of 20 repositories, 74 distinct source files and 132 cited ranges. No model, credentials or network connection is needed for either command.

* [Four-step hospital check](acceptance/README.md) explains the local adapter, negative controls, limits and clinical review.
* [Analysis run order](RUNBOOK.md) lists the protected inputs, runtime environments, exact commands and expected checks.
* [Source attribution](NOTICE.md) lists data and model sources, checksums and access conditions.
* [Analysis map](METHODS.md) links each result to the calculation and explains which comparisons use a clinical reference.

After installing the analysis dependencies, run `python -B check_methods.py` for a second data-free check. It tests ECG timing, ejection fraction parsing, weighted estimates, paired calculations and array layout with synthetic inputs.

## Verify a clean distribution

`SHA256SUMS.txt` lists each unmodified file in this directory except the checksum list itself. Run the following before creating any outputs.

~~~sh
python -B -S verify_package.py
~~~

## Data handling

Use the complete analysis only in a secure environment authorized for the relevant data. The package omits waveforms, identifiers, clinical tables, fitted weights, reference subsets, patient scores and credentials. The scripts recreate sensitive intermediate files locally. Use a dedicated, access-controlled working directory outside synchronization services. Keep local identifiers, credentials, payload tags, cached arrays and event logs there. Never redistribute a populated working directory.

Clinical thresholds in the research code reproduce the studied applications. The hospital checks require independent local limits, evidence and sign-off before use. No output constitutes permission for clinical deployment.

''',
    'RUNBOOK.md': r'''# Reproduction instructions

The commands below use PowerShell and start in a pristine distribution. Run blocks in order in the same shell. Stop on the first failure. Keep assertions enabled. Do not share intermediate outputs or use untrusted pickles or checkpoints. No patient data are needed for the acceptance tests or offline source inventory in [README.md](README.md).

## Local workspace

Use a restricted, writable directory for the code and a separate restricted data directory. Set `MIMIC_ROOT` to the latter in the execution environment. Reserve at least 100 GB in addition to the input collections, model environments and temporary graphics or waveform files. Keep the code directory outside synchronized storage even when the data directory is separate. Public files and downloaded models are cached alongside some scripts.

The clinical inputs under `MIMIC_ROOT` must have the following relative names. Use the original compressed tables. Recompressing the echo table changes its file digest.

~~~text
MIMIC4_Data/hosp/patients.csv.gz
MIMIC4_Data/hosp/admissions.csv.gz
MIMIC4_Data/hosp/diagnoses_icd.csv.gz
MIMIC4_Data/hosp/omr.csv.gz
MIMIC4_Data/icu/icustays.csv.gz
mimic-iv-ed-2.2/ed/edstays.csv.gz
MIMIC-IV-Echo-1.0.1/structured-measurement.csv.gz
MIMIC-IV-ECG-1.0/record_list.csv
MIMIC-IV-ECG-1.0/machine_measurements.csv
~~~

Use the data releases listed in [NOTICE.md](NOTICE.md). The waveform client requests just the required records from the authorized repository. Use a locally authenticated PhysioNet client. Never put credentials in this package, a script or a command history.

## Reference environment and synthetic checks

The analysis environment used 64-bit Windows, Python 3.13.17 and CPU PyTorch 2.8.0. The credentialed download used a separate Python 3.15 environment with `physionet==0.3.0`. Graphics have their own environment. The public source check uses Git for optional live comparison. R 4.6.0 is needed for the independent array-layout check.

~~~powershell
$env:PYTHONUTF8 = '1'
if (-not $env:MIMIC_ROOT) { throw 'Set MIMIC_ROOT to the authorized working directory.' }
python -B -S verify_package.py
python -B -S acceptance/test_acceptance.py -v
python -B -S repositories/verify_sources.py
python -m pip install -r requirements.txt
python -B check_methods.py
Set-Location cohort
python -m models.prepare
python -m models.prepare --check-only
python -m models.synthetic --workers 3 --output models/synthetic_check.json
~~~

The preparation step fetches revision-pinned public sources and two sets of weights. It checks hashes before use. The synthetic comparison checks the local preprocessing against the pinned source, the model outputs, incomplete metadata, repeatability and worker consistency. Keep the resulting JSON for the baseline check.

## Clinical cohort and original inference

~~~powershell
python cohort.py
py -3.15 zip_target.py
py -3.15 fetch.py 6
py -3.15 repair.py
python signals.py test
python streamqc.py
Set-Location ../validation
python check_fixed.py
python baseline.py
Set-Location ../screening
python screening_io.py --default
python screening_io.py
python portrait.py
python factorial.py
python mix_test.py
python performance.py
Set-Location ../validation
python reference_sets.py mimic
python rhythm.py
python stats_inference.py
~~~

Do not limit acquisition to the final 24,941 screening records. The original batching also included companion recordings that contributed to preprocessing. The manifest contains 27,820 selected ECGs. The integrity checks use the source directory, byte lengths and CRC values. Quality control leaves 5,549 recordings in the first sequence and 21,681 in the additional sequence. The analysis uses one screening ECG per patient. Reference predictions, target ordering and score alignment must pass the assertions before continuing.

The client checks existing files and fills missing pairs. If access or byte-range support fails, resolve the issue with the official source. Never substitute a larger or smaller batch, skip missing records or relax a checksum.

## Additional clinical outputs and public signal libraries

Use the CPU environment in `validation`. The ONNX libraries below are isolated from the main Python environment.

~~~powershell
python -m pip install --target ort --no-deps onnx==1.24.0 onnxruntime==1.32.0 protobuf==7.37.1 ml_dtypes==0.7.0 flatbuffers==26.12.11 packaging==26.4
python heads_fetch.py
python heads_mini.py
python heads_eval.py
python head_metrics.py
python full_fetch.py ptb 6
python full_fetch.py china 6
python full_cross.py
python full_qc.py
python duplicate_check.py
python public_signals.py ptb shaoxing ningbo
python sampling.py
~~~

The public scripts verify original archives and cross-check the two Chinese releases. The quality-control sequence gives priority to Shaoxing, then PTB-XL, then Ningbo. Verify the exclusions before inference. Preserve the reference samples, raw public archives and cached public arrays for the later dictionary and alignment checks. Avoid sorting configuration keys or changing the order of the input files.

## Repeated inference and local reference sizes

The reference GPU runtime used CUDA 12.4 with PyTorch 2.6.0 and TF32 disabled. The wheel installer below targets the original Windows Python environment. It verifies the archive and isolates it under `validation/gpu`. On another platform, use a compatible isolated CUDA environment. Retain the original CPU environment for CPU commands. Scores very close to a threshold require a numerical check on each backend.

~~~powershell
python download_gpu.py
python engine.py test
python execute.py
python stats_inference.py --transfer
python site_metrics.py
~~~

The executor must report `complete` with a true value. It evaluates each reference source on each destination and the reference-size configurations. An interrupted process may resume only when the input hashes, software, hardware and saved configuration agree. Use a new secure working copy if anything has changed.

## Clinical labels, companion exchanges and alternative preprocessing

~~~powershell
Set-Location ../diagnoses
python l77_extract.py
python supervised.py
python l77_analysis.py ptb shaoxing ningbo
python check77.py
python paired_full.py
python companion_batches.py
python preprocessing.py
python companion_limit.py
python composition.py
python single_record.py
python transfer.py
python recheck_pairs.py
python additional_tests.py
python hypertrophy.py
python outcome.py
Set-Location ../validation
python margins.py
~~~

The label checks use the original output dictionaries. The paired full-cohort tables are secondary because they include reference records. `companion_limit.py` reconstructs the original float32 samples and checks them before comparing the same 1,024 targets in full batches. Allow additional memory for this operation. `recheck_pairs.py` verifies paired intervals against the first execution using a separate temporary directory.

## Transformer and population comparisons

~~~powershell
Set-Location ../comparison
python -m pip install --no-deps --target dependencies -r dependencies.txt
python weights.py
python sources.py
python transformer.py --check
python transformer.py
python paired_diagnoses.py
python classification_checks.py
python components.py
python verify_encoder.py
python groups.py
python disparities.py
~~~

The WCR evaluation is limited to PTB-XL, Shaoxing and Ningbo. The two checkpoints and the reviewed implementation are fetched independently. A regenerated upstream source archive may have a different digest. Recheck the underlying files before attributing such a difference to a model change. The population comparisons use the US supervised model scores only.

## Separate example from a public prediction script

The native MXNet check uses the pinned Windows runtime. Keep the legacy runtime isolated. Do not substitute an unverified library. Use R solely for the independent verification of synthetic positions.

~~~powershell
Set-Location ../survival_example
python replay.py --mode reference --fetch
Rscript --vanilla layout.R
python replay.py --mode gpu --micro 2
python singletons.py --mode native
python singletons.py --mode gpu
python checks.py
~~~

If CUDA Graph capture is unavailable, the singleton GPU command also accepts `--direct`. Include the same reference checks. No clinical event labels are used by this example.

## Independent source verification

Return to the release root from the example directory. Use the commands below to compare the pinned files and commit dates over the network. The last command also checks current upstream metadata. Later changes can cause this last command to fail even when the historical file checks pass.

~~~powershell
Set-Location ..
python repositories/verify_sources.py --online
python repositories/verify_sources.py --live
~~~

These checks send requests only for public repositories and model metadata. Never replace the pinned revisions with current defaults to clear a mismatch. Network limits and revised metadata may require manual confirmation in the identified repository.

''',
    'acceptance/README.md': r'''# Four steps before clinical use

Use this interface for a service intended to give a deterministic, patient-specific result. It can check several binary and continuous outputs together. The checker uses Python 3.10 or later and the standard library. It does not open clinical files, load models, connect to a network or write individual results.

From this directory, run `python -B -S test_acceptance.py -v`. Then try this synthetic example in Python.

~~~python
from test_acceptance import exercise, clinical

technical = exercise()
print(technical["technical"], technical["calls"])
print(clinical(technical)["status"])
print(clinical(technical, (-0.01622, -0.01251))["status"])
print(clinical(technical, (-0.00677, 0.00193))["status"])
~~~

Expected outputs are `CLEAR 49`, `READY_FOR_REVIEW`, `STOP` and `HOLD`. All scores, controls and intervals used by this example are synthetic. The model owner and clinical service must choose the real requirements in advance.

## 1. Verify the service and the identity of each recording

Lock the intended population, devices, lead order, sampling, units, processing, model, decision rules, runtime and review plan. Record the approved values in `expected`. Obtain `observed` independently from the loaded service. The dictionaries must match exactly. Both need non-empty string values for `model`, `preprocessing`, `contract`, `outputs`, `runtime` and `policy`. Use independently verified file or configuration digests. The checker compares the supplied strings.

The local adapter `run(batch)` accepts a tuple of pairs `(ticket, payload)`. A ticket is a temporary random string. The payload consists of immutable bytes containing only the signal and required metadata. Keep clinical reference labels away from the adapter. For every recording, yield `(ticket, tag, values, bits)`. The returned order may differ.

* At decoding, create `tag` with `acceptance.marker(payload)`. Propagate it through the same internal indexes as the recording, including sorting, chunking, asynchronous returns and merging. A tag rebuilt from the final position cannot reveal a swapped record.
* Use synthetic inputs with identifiable lead, time and patient positions to check internal cropping, padding and ordering independently.
* Each `values` entry is an unrounded finite score. For binary tasks, `bits` must contain the decision reported by the service. For continuous outputs it must contain `None`. Do not manufacture decisions from the returned scores. Use native Python numbers and booleans, in declared order, even for a one-output service.
* `Head(name, cut, tolerance, lower=0., upper=1., higher=True)` defines the allowed range, working threshold and absolute score tolerance. The positive rule is greater than or equal to the threshold, or less than or equal when `higher=False`. Use `cut=None` for a continuous output. Other decision rules need their own implementation.

## 2. Check rejection, repeatability and order

Supply valid targets, two independent companion pools and at least one invalid control. Tickets and byte payloads must be unique across all sets. Every malformed example must cause `InvalidInput` before any output is returned. An empty response or a late rejection fails. Include realistic invalid units, missing leads and length errors in the local test plan.

Use `acceptance.probe(run, targets, ordinary, stress, invalid, heads=heads, expected=expected, observed=observed, sizes=sizes, width=width, repeats=3)`. The routine always tests individual recordings and requires at least two different batch sizes above the number of targets per block. Include the maximum supported batch size. Each companion pool needs at least the largest size minus one records. Reproduce a session at least three times. The routine also reverses order and exchanges the first and last positions.

## 3. Exchange the other patients

Hold the target recordings and their positions constant. Vary the other patients. Test representative clinical mixtures and specified extremes such as low versus high limb-lead voltage. Use an independently record-wise control in both settings. Repeat for every intended device, runtime and queue configuration. The calling team supplies the two pools and documents their relevance.

For each output, `by_head` reports the maximum span, number exceeding tolerance and number crossing the threshold. `repeat` measures identical runs, `order` changes positions, `peers` changes companions and `all` combines all conditions. Require zero binding errors, zero decision changes and zero targets above the declared score tolerance. The example tolerance of 0.00002 applies to the demonstration scale. Choose tolerances for the actual measurement units.

Count distinct targets across runs. A failure on one device or in one subgroup cannot be averaged away. Exceptions halt evaluation. Independently check event delivery, cancellations and late callbacks in the clinical queue.

## 4. Review the clinical evidence and the change plan

Supply all planned site, task and subgroup cells to `acceptance.review(technical, rules, intervals, checks)`. Confirm that all technical runs passed before submitting any result for review. Each cell in `rules` maps a metric to `(">", lower_limit)` or `("<", upper_limit)`. Each matching cell in `intervals` maps that metric to the two unrounded endpoints of its 95% interval. Rates are fractions. Differences are candidate minus reference. Half a percentage point is 0.005.

Each cell requires local absolute sensitivity and specificity requirements and paired differences for those two rates. The eight example relative limits in `EXAMPLE` also cover discrimination, average precision, total error, Brier score and calibration. The clinical review requires justified absolute limits in addition to any relative criteria. Treat insufficient, degenerate or unverified evidence as missing. Supply `None` for the corresponding interval. The checker does not estimate intervals. Continuous outcomes without a clinical cut require a separate clinical evaluation.

For the seven entries in `CHECKS`, responsible staff must confirm the signed plan, patient binding, independent evaluation, adequate precision, subgroup review, a silent trial and monitoring with a rollback plan. The demonstration fills these fields automatically for synthetic tests only. Repeat the sequence after changes to software, weights, preprocessing, devices, runtime or scheduling.

* `STOP` indicates a technical failure or evidence outside an allowed limit.
* `HOLD` indicates incomplete evidence or insufficient precision.
* `READY_FOR_REVIEW` submits the evidence for human review. Clinical, technical and regulatory decisions remain separate.

Store inputs, tickets, tags, score vectors and logs in the authorized environment. Apply disclosure controls to summaries before sharing.

''',
    'acceptance/acceptance.py': r'''"""Offline, deterministic, per-record acceptance checks. Python 3.10+, standard library.

No networking, file reads, or patient-level output.
Use test_acceptance.py for a complete synthetic adapter. Review README.md before use.
"""

import hashlib
import math
from dataclasses import dataclass
from numbers import Real


@dataclass(frozen=True)
class Head:
    name: str
    cut: float | None  # None for a continuous output
    tolerance: float  # maximum absolute span, original score units
    lower: float = 0.0
    upper: float = 1.0
    higher: bool = True  # >= cut. False uses <= cut.


class InvalidInput(ValueError):
    """Adapter translates ONLY the engine's specified QC rejection to this class."""


def marker(payload):
    """Local comparison only. Never export this fingerprint."""
    return hashlib.sha256(payload).digest()


def _require(condition, code):
    if not condition:
        raise ValueError(code)


def _real(x):
    return isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(float(x))


def _panel(heads):
    _require(heads and all(isinstance(h, Head) for h in heads), "heads")
    _require(len({h.name for h in heads}) == len(heads), "duplicate head")
    for h in heads:
        _require(
            isinstance(h.name, str) and h.name.strip() and type(h.higher) is bool, "invalid head"
        )
        _require(
            all(_real(v) for v in (h.lower, h.upper, h.tolerance))
            and h.lower < h.upper
            and 0 <= h.tolerance < h.upper - h.lower,
            "invalid score limits",
        )
        _require(h.cut is None or (_real(h.cut) and h.lower < h.cut < h.upper), "invalid cut")


def _decision(value, head):
    if head.cut is None:
        return None
    return value >= float(head.cut) if head.higher else value <= float(head.cut)


def _one(run, batch, heads):
    # Every reply must carry the source token AND an independently propagated input tag.
    seen = {}
    source = dict(batch)
    for key, tag, values, bits in run(tuple(batch)):
        _require(key in source and key not in seen, "duplicate or unknown reply")
        _require(tag == marker(source[key]), "binding mismatch")
        _require(len(values) == len(bits) == len(heads), "incomplete reply")
        row = []
        for x, bit, head in zip(values, bits, heads):
            _require(_real(x) and head.lower <= float(x) <= head.upper, "score range")
            _require(bit is _decision(float(x), head), "decision mismatch")
            row.append(float(x))
        seen[key] = tuple(row)
    _require(len(seen) == len(batch), "missing reply")
    return seen


def probe(
    run, targets, ordinary, stress, invalid, *, heads, expected, observed, sizes, width=1, repeats=3
):
    """Run steps 1–3. Only summary counts leave the call. Any exception blocks review.

    Rows are (local_ticket, immutable_bytes). No labels. The declared batch sizes
    exclude 1, which is always tested. For every target block each size uses the
    same targets and fixed positions with ordinary versus stress peers.
    """
    heads, sizes = tuple(heads), tuple(sizes)
    _panel(heads)
    keys = {"model", "preprocessing", "contract", "outputs", "runtime", "policy"}
    _require(
        isinstance(expected, dict)
        and keys <= expected.keys()
        and expected == observed
        and all(isinstance(x, str) and x.strip() for x in expected.values()),
        "release mismatch",
    )
    _require(
        type(repeats) is int and repeats >= 3 and type(width) is int and width >= 1,
        "replicate design",
    )
    _require(
        len(sizes) >= 2
        and all(type(n) is int and n > width for n in sizes)
        and len(set(sizes)) == len(sizes),
        "two or more distinct batch sizes required",
    )
    targets, ordinary, stress, invalid = map(tuple, (targets, ordinary, stress, invalid))
    _require(
        targets and invalid and min(len(ordinary), len(stress)) >= max(sizes) - 1,
        "insufficient test inputs",
    )
    rows = targets + ordinary + stress + invalid
    _require(
        all(type(k) is str and k and type(x) is bytes for k, x in rows)
        and len({k for k, _ in rows}) == len(rows),
        "invalid or duplicate ticket",
    )
    _require(len({x for _, x in rows}) == len(rows), "duplicate byte payload across test sets")
    for row in invalid:
        try:
            # A result emitted before a subsequent rejection is still a failure.
            next(iter(run((row,))))
        except InvalidInput:
            continue
        except StopIteration:
            pass
        raise ValueError("invalid control accepted")

    fields = ("repeat", "order", "peers", "all")
    summary = {name: [{"max_span": 0.0, "over": 0, "flips": 0} for _ in heads] for name in fields}
    bad = {name: 0 for name in fields}
    calls = 0

    chosen = {k for k, _ in targets}

    def repeated(batch, n):
        nonlocal calls
        calls += n
        return [{k: v for k, v in _one(run, batch, heads).items() if k in chosen} for _ in range(n)]

    for start in range(0, len(targets), width):
        focus = targets[start : start + width]
        groups = {mode: [] for mode in fields}
        for r in focus:
            groups["repeat"].append(repeated((r,), repeats))
        for n in sizes:
            m = n - len(focus)
            a, b = [
                focus + tuple(pool[(start + j) % len(pool)] for j in range(m))
                for pool in (ordinary, stress)
            ]
            u, v = repeated(a, repeats), repeated(b, repeats)
            groups["repeat"].extend((u, v))
            for batch, baseline in ((a, u[0]), (b, v[0])):
                swapped = batch[-1:] + batch[1:-1] + batch[:1]
                groups["order"].append([baseline, *repeated(batch[::-1], 1), *repeated(swapped, 1)])
            groups["peers"].append([u[0], v[0]])
        groups["all"] = [
            [value for mode in ("repeat", "order") for group in groups[mode] for value in group]
        ]
        for key, _ in focus:
            for mode, replicates in groups.items():
                fail = False
                for i, h in enumerate(heads):
                    spans, flips = [], []
                    for group in replicates:
                        z = [rec[key][i] for rec in group if key in rec]
                        if not z:
                            continue
                        lo, hi = min(z), max(z)
                        spans.append(hi - lo)
                        flips.append(_decision(lo, h) != _decision(hi, h))
                    span = max(spans)
                    over = span > h.tolerance
                    row = summary[mode][i]
                    row["max_span"] = max(row["max_span"], span)
                    row["over"] += int(over)
                    row["flips"] += int(any(flips))
                    fail |= over or any(flips)
                bad[mode] += int(fail)
    return {
        "technical": "STOP" if bad["all"] else "CLEAR",
        "targets": len(targets),
        "calls": calls,
        "invalid_rejected": len(invalid),
        "heads": [h.name for h in heads],
        "sizes": sizes,
        "width": width,
        "repeats": repeats,
        "failed_targets": bad,
        "by_head": summary,
    }


# Example margins in proportion units. Freeze a locally justified policy before testing.
EXAMPLE = {
    "d_auc": (">", -0.005),
    "d_ap": (">", -0.005),
    "d_sensitivity": (">", -0.005),
    "d_specificity": (">", -0.005),
    "d_error": ("<", 0.005),
    "d_brier": ("<", 0.002),
    "d_abs_intercept": ("<", 0.05),
    "d_abs_slope_error": ("<", 0.05),
}
CHECKS = (
    "scope_signed",
    "verified_binding",
    "independent_test",
    "adequate_precision",
    "subgroups_reviewed",
    "silent_trial",
    "monitor_and_rollback",
)


def review(technical, rules, intervals, checks):
    """Step 4. Read approved aggregate CI endpoints, never labels or patient rows.

    Keys of rules and intervals are all planned site/task/stratum cells. Rules
    are maps metric -> (direction, limit), intervals are metric -> (lower, upper).
    Missing evidence is HOLD, not evidence of harm. No result authorizes deployment.
    """
    if technical.get("technical") == "STOP":
        return {"status": "STOP", "reason": "technical"}
    if (
        technical.get("technical") != "CLEAR"
        or technical.get("targets", 0) <= 0
        or technical.get("failed_targets", {}).get("all") != 0
        or not rules
        or any(checks.get(k) is not True for k in CHECKS)
    ):
        return {"status": "HOLD", "reason": "evidence"}
    count = missing = outside = uncertain = 0
    core = {"sensitivity", "specificity", "d_sensitivity", "d_specificity"}
    for cell, tests in rules.items():
        if not core.issubset(tests):
            missing += 1
        for name, (direction, bound) in tests.items():
            _require(direction in ("<", ">") and _real(bound), "invalid rule")
            if name in core:
                _require(
                    direction == ">"
                    and ((-1 < bound <= 0) if name.startswith("d_") else (0 < bound < 1)),
                    "bad classification rule",
                )
            interval = intervals.get(cell, {}).get(name)
            if interval is None:
                missing += 1
                continue
            lo, hi = interval
            _require(_real(lo) and _real(hi) and lo <= hi, "invalid interval")
            if name in core:
                _require(
                    (-1 if name.startswith("d_") else 0) <= lo <= hi <= 1,
                    "rates must be proportions",
                )
            count += 1
            if lo == hi:
                missing += 1
            elif hi < bound if direction == ">" else lo > bound:
                outside += 1
            elif not (lo > bound if direction == ">" else hi < bound):
                uncertain += 1
    return {
        "status": "STOP" if outside else "HOLD" if missing or uncertain else "READY_FOR_REVIEW",
        "intervals": count,
        "insufficient": missing,
        "outside": outside,
        "uncertain": uncertain,
    }
''',
    'acceptance/test_acceptance.py': r'''"""Self-contained synthetic example and regression tests."""

import json
import unittest
import acceptance as g

PIN = dict(
    model="demo",
    preprocessing="identity",
    contract="ASCII unsigned integers",
    outputs="risk, raw",
    runtime="synthetic",
    policy="cut0.5",
)
HEADS = (g.Head("risk", 0.50, 2e-5), g.Head("raw", None, 0.01, 0.0, 100.0))


def rows(prefix, values):
    return [(prefix + str(i), str(v).encode("ascii")) for i, v in enumerate(values)]


def adapter(batch):
    for token, raw in batch:
        if not raw.isdigit():
            raise g.InvalidInput()
        v = int(raw)
        yield token, g.marker(raw), (v / 100.0, v), (v >= 50, None)


def exercise(run=adapter, **options):
    params = dict(heads=HEADS, sizes=(3, 8), width=2, repeats=3, expected=PIN, observed=PIN.copy())
    params.update(options)
    return g.probe(
        run,
        rows("t", (49, 50, 51)),
        rows("a", range(1, 9)),
        rows("b", range(90, 98)),
        [("x", b"invalid")],
        **params,
    )


def clinical(tech, interval=(-0.003, 0.002), complete=True):
    # Synthetic CI endpoints, invented for software testing only.
    rules = {"unit-A": {**g.EXAMPLE, "sensitivity": (">", 0.70), "specificity": (">", 0.80)}}
    intervals = {"unit-A": {k: (-0.001, 0.001) for k in g.EXAMPLE}}
    intervals["unit-A"].update(
        sensitivity=(0.76, 0.81), specificity=(0.82, 0.88), d_specificity=interval
    )
    checks = dict.fromkeys(g.CHECKS, True)
    checks["independent_test"] = complete
    return g.review(tech, rules, intervals, checks)


class Tests(unittest.TestCase):
    def test_clear(self):
        t = exercise()
        self.assertEqual(t["technical"], "CLEAR")
        self.assertEqual(t["targets"], 3)
        self.assertEqual(t["calls"], 3 * 3 + 2 * 2 * (3 * 2 + 4))
        self.assertEqual(clinical(t)["status"], "READY_FOR_REVIEW")

    def test_binding(self):
        def wrong(batch):
            v = list(adapter(batch))
            return [(row[0], *v[-i - 1][1:]) for i, row in enumerate(v)]

        with self.assertRaisesRegex(ValueError, "binding"):
            exercise(wrong)
        with self.assertRaisesRegex(ValueError, "release"):
            exercise(observed={**PIN, "runtime": "another"})

    def test_dropped(self):
        def dropped(batch):
            return list(adapter(batch))[:-1]

        with self.assertRaisesRegex(ValueError, "missing"):
            exercise(dropped)

    def test_position(self):
        def order(batch):
            for i, (key, tag, (p, z), bits) in enumerate(adapter(batch)):
                yield key, tag, (p, z + 0.1 * i), bits

        t = exercise(order)
        self.assertEqual(t["failed_targets"]["order"], 3)
        self.assertEqual(t["failed_targets"]["peers"], 0)

        def swap_only(batch):
            swapped = len(batch) == 8 and batch[-1][0] == "t0" and batch[1][0] == "t1"
            for key, tag, (p, z), bits in adapter(batch):
                yield key, tag, (p, z + 0.1 if swapped and key == "t0" else z), bits

        t = exercise(swap_only)
        self.assertEqual(t["technical"], "STOP")
        self.assertEqual(t["failed_targets"]["order"], 1)
        self.assertEqual(t["failed_targets"]["peers"], 0)

    def test_peer_flip_even_within_tolerance(self):
        def shift(batch):
            for key, tag, (p, z), _ in adapter(batch):
                if p == 0.50 and any(x == b"90" for _, x in batch):
                    p -= 0.000001
                yield key, tag, (p, z), (p >= 0.50, None)

        t = exercise(shift)
        self.assertEqual(t["technical"], "STOP")
        self.assertEqual(t["by_head"]["peers"][0]["over"], 0)
        self.assertEqual(t["by_head"]["peers"][0]["flips"], 1)
        self.assertEqual(clinical(t)["status"], "STOP")

    def test_repeat(self):
        state = [0]

        def drift(batch):
            state[0] += 1
            for key, tag, (p, z), bits in adapter(batch):
                yield key, tag, (p, z + 0.1 * (state[0] % 2)), bits

        self.assertEqual(exercise(drift)["failed_targets"]["repeat"], 3)

    def test_qc(self):
        def ignore(batch):
            if batch[0][1] == b"invalid":
                return ()
            return adapter(batch)

        with self.assertRaisesRegex(ValueError, "invalid control"):
            exercise(ignore)

        def reject_after_output(batch):
            if batch[0][1] == b"invalid":
                yield batch[0][0], g.marker(batch[0][1]), (0.31, 31), (False, None)
                raise g.InvalidInput()
            yield from adapter(batch)

        with self.assertRaisesRegex(ValueError, "invalid control"):
            exercise(reject_after_output)

    def test_nonfinite(self):
        def broken(batch):
            for key, tag, (p, z), bits in adapter(batch):
                yield key, tag, (float("nan"), z), bits

        with self.assertRaisesRegex(ValueError, "score range"):
            exercise(broken)

    def test_cut(self):
        def wrong_bit(batch):
            for key, tag, values, _ in adapter(batch):
                yield key, tag, values, (values[0] > 0.50, None)

        with self.assertRaisesRegex(ValueError, "decision mismatch"):
            exercise(wrong_bit)

    def test_clinical(self):
        t = exercise()
        self.assertEqual(clinical(t, (-0.01622, -0.01251))["status"], "STOP")
        self.assertEqual(clinical(t, (-0.00677, 0.00193))["status"], "HOLD")
        self.assertEqual(clinical(t, (-0.005, 0.00193))["status"], "HOLD")
        self.assertEqual(clinical(t, (0.0, 0.0))["status"], "HOLD")
        self.assertEqual(clinical(t, None)["status"], "HOLD")
        self.assertEqual(clinical(t, complete=False)["status"], "HOLD")
        with self.assertRaisesRegex(ValueError, "invalid interval"):
            clinical(t, (0.20, -0.05))


if __name__ == "__main__":
    t = exercise()
    print(
        json.dumps(
            {
                "synthetic_only": True,
                "technical": t["technical"],
                "targets": t["targets"],
                "valid_calls": t["calls"],
                "review": clinical(t),
            },
            ensure_ascii=False,
        )
    )
    unittest.main()
''',
    'check_methods.py': r'''"""Exercise cohort timing, weighted estimates and array layout on synthetic values."""
from datetime import datetime, timedelta
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    root = Path(__file__).resolve().parent
    sys.path[:0] = [
        str(root / folder)
        for folder in ("diagnoses", "validation", "screening", "cohort", "survival_example")
    ]
    with TemporaryDirectory() as folder:
        os.environ["MIMIC_ROOT"] = folder
        import clinical_records as records
        import performance
        import stats_inference
        import l77_analysis
        import checks

        synthetic = Path(folder) / "echo.csv"
        synthetic.write_text(
            "subject_id,measurement_id,measurement_datetime,test_type,measurement,result,unit\n"
            "1,sample,2000-01-03 00:00:00,TTE,biplane_lvef,40,%\n",
            encoding="ascii",
        )
        echoes, *_ = records.echo(synthetic)
        current = echoes[0][1][0]
        assert current.t == datetime(2000, 1, 3) and current.lo == current.hi == 40
        prior = (current.t - timedelta(hours=24), 1)
        simultaneous = (current.t, 2)
        assert records.previous([prior, simultaneous], current.t, 24) == prior
        assert records.previous([simultaneous], current.t, 24) is None
        assert records.previous([prior], current.t + timedelta(seconds=1), 24) is None
        performance.check()
        stats_inference.smoke()
        l77_analysis.smoke()
        checks.layout()
    print("Synthetic timing, weighting, paired inference and layout checks passed.")


if __name__ == "__main__":
    main()

''',
    'cohort/clinical_records.py': r'''"""Parse LVEF and ECG timing, care settings and historical preprocessing membership."""

import argparse, bisect, collections, csv, datetime as dt, gzip, hashlib, json, math
import os, re, statistics, sys, time
from pathlib import Path
from collections import Counter, defaultdict, namedtuple
from datetime import timedelta as TD


EFS = ("biplane_lvef", "lvef_3d", "lvef", "lvef_upper")


# Store a presence bit, never export measurements or report text.
def keyflag(k, flags):
    if k not in flags:
        flags[k] = 1 << len(flags)
    return flags[k]


F = Counter()


def rows(fn, required):
    o = gzip.open if str(fn).lower().endswith(".gz") else open
    with o(fn, "rt", encoding="utf-8-sig", newline="") as h:
        rr = csv.reader(h)
        col = [x.lower().strip() for x in next(rr)]
        if len(set(col)) != len(col) or not set(required.split()).issubset(col):
            raise ValueError("Schema mismatch for " + Path(fn).name + "; required " + required)
        ix = {x: i for i, x in enumerate(col)}
        for row in rr:
            if not row:
                continue
            if len(row) != len(col):
                raise ValueError(
                    "CSV column count error in " + Path(fn).name + " line " + str(rr.line_num)
                )
            yield row, ix


def stamp(s):
    s = s.strip()
    if len(s) < 16:
        return None
    try:
        t = dt.datetime.fromisoformat(s)
        if t.tzinfo is not None:
            raise RuntimeError("Use naive, consistent MIMIC timestamps.")
        return t
    except ValueError:
        return None


def num(s):
    try:
        n = float(s)
        if math.isfinite(n):
            return n
    except (TypeError, ValueError):
        pass


def clean(x):
    return x.strip().lower()


def uid(s):
    if not s.isdigit():
        raise ValueError("Missing or non-integer identifier.")
    return int(s)


def snap(n):
    return str(n) if n < 3 else "3+"


def band(l, h, cut=40):
    return "L" if h <= cut else "H" if l >= 50 else "M" if l > cut and h < 50 else "X"


def parse_ef(s, u):
    # No imputation from one-sided inequalities, missing upper bounds or fractions.
    s = s.strip().lower().replace("％", "%")
    if s in ("", "null", "na", "n/a", "nan", "none", "not measured", "-"):
        return None
    if clean(u) not in ("%", "percent", "pct", "％", ""):
        return "unit"
    m = re.fullmatch(r"(\d{1,3}(?:\.\d+)?)\s*%?(?:\s*(?:[-~–—]|to)\s*(\d{1,3}(?:\.\d+)?)\s*%?)?", s)
    if not m:
        return "format"
    lo = float(m[1])
    hi = float(m[2] or m[1])
    if not 1 < lo <= hi <= 100:
        return "bounds"
    return (lo, hi)


TTE = namedtuple("TTE", "t id lo hi method")


def adjudicate(vals, permissive=False):
    def elem(k):
        c = vals.get(k, ())
        if not c:
            return None
        if len(c) > 1 or isinstance(next(iter(c)), str):
            return "bad"
        return next(iter(c))

    b, d, l, h = (elem(k) for k in EFS)
    if "bad" in (b, d, l, h):
        return "invalid_or_duplicate"
    obs = []
    for z, label in ((b, "BP"), (d, "3D")):
        if z:
            obs.append((*z, label))
    if l:
        if h:
            if h[0] != h[1] or h[0] < l[0] or (l[1] != l[0] and l[1] != h[0]):
                return "reversed_or_conflict"
            obs.append((l[0], h[1], "REP"))
        elif l[0] != l[1]:
            obs.append((*l, "REP"))
        elif permissive:
            obs.append((*l, "SINGLE"))
    if not obs:
        return "lower_only" if l else "upper_only" if h else "no_EF"
    if len({band(a, b) for a, b, _ in obs}) > 1:
        return "discordant"
    return obs[0]


def echo(fn):
    data = {}
    fields = Counter()
    nonempty = Counter()
    cells = Counter()
    flags = {}
    present = defaultdict(int)
    print("Reading TTE measurements ...", flush=True)
    for r, i in rows(
        fn, "subject_id measurement_id measurement_datetime test_type measurement result unit"
    ):
        if clean(r[i["test_type"]]) != "tte":
            continue
        sid = uid(r[i["subject_id"]])
        mid = r[i["measurement_id"]].strip()
        if not mid:
            raise ValueError("Missing measurement_id")
        key = (sid, mid)
        v = data.get(key)
        if v is None:
            v = data[key] = [r[i["measurement_datetime"]], {}]
        if r[i["measurement_datetime"]] != v[0]:
            v[0] = None
        k = clean(r[i["measurement"]])
        fields[k] += 1
        raw = r[i["result"]].strip()
        u = clean(r[i["unit"]])
        if raw:
            nonempty[k] += 1
            if re.fullmatch(r"[a-z_][a-z0-9_]*", k) and clean(raw) not in (
                "null",
                "na",
                "nan",
                "n/a",
                "-",
                "not measured",
                "unknown",
                "not assessed",
                "unable to assess",
            ):
                if len(flags) > 2048:
                    raise ValueError("Unexpectedly many field names. Confirm table dictionary.")
                present[key] |= keyflag(k, flags)
        if k not in EFS:
            continue
        z = parse_ef(raw, u)
        cells[
            k,
            "percent" if u in ("%", "percent", "pct", "％") else "empty" if not u else "other",
            z if isinstance(z, str) else "blank" if not z else "numeric",
        ] += 1
        if z is not None:
            v[1].setdefault(k, set()).add(z)
    if not data or not (set(fields) & set(EFS)):
        raise ValueError("No TTE studies / unknown EF vocabulary.")
    F["TTE_studies"] = len(data)
    live = defaultdict(list)
    alltimes = defaultdict(list)
    for (s, j), (time_s, val) in data.items():
        t = stamp(time_s or "")
        if t is None:
            F["TTE_bad_or_conflicting_time"] += 1
            continue
        alltimes[s].append(t)
        for perm in (False, True):
            z = adjudicate(val, perm)
            if isinstance(z, str):
                if not perm:
                    F["TTE_" + z] += 1
                continue
            tte = TTE(t, j, *z)
            live[s, perm].append(tte)
            if not perm:
                F["TTE_accepted_" + z[2]] += 1
    out = [defaultdict(list), defaultdict(list)]
    for (s, p), ls in live.items():
        seen = {}
        for a in sorted(ls):
            if a.t in seen:
                if not p:
                    F["TTE_same_time_extra"] += 1
                if seen[a.t] and a[2:] != seen[a.t][2:]:
                    seen[a.t] = None
                    if not p:
                        F["TTE_same_time_conflict"] += 1
            else:
                seen[a.t] = a
        out[int(p)][s] = [x for x in seen.values() if x is not None]
    for s, ts in alltimes.items():
        alltimes[s] = sorted(set(ts))
    F["TTE_subjects_with_time"] = len(alltimes)
    F["TTE_strict_unique_times"] = sum(len(x) for x in out[0].values())
    if not F["TTE_strict_unique_times"]:
        raise ValueError(
            "No usable EF. Check IDs, timestamps, units, bounds and field definitions."
        )
    return out, alltimes, fields, nonempty, cells, present, flags


def ecg(fn, keep=None):
    if not fn:
        raise ValueError("record_list.csv required")
    by = defaultdict(list)
    seen = {}
    conflict = set()
    for r, i in rows(fn, "subject_id study_id ecg_time path"):
        s, j = uid(r[i["subject_id"]]), uid(r[i["study_id"]])
        F["record_list_rows"] += 1
        t = stamp(r[i["ecg_time"]])
        if not t or not r[i["path"]].strip():
            F["ECG_bad_time_or_path"] += 1
            continue
        if (s, j) in seen:
            F["ECG_duplicate_key"] += 1
            if seen[s, j] != t:
                conflict.add((s, j))
        else:
            seen[s, j] = t
    if not seen:
        raise ValueError("No usable ECG. Check timestamps, identifiers and path.")
    F["ECG_conflict_keys"] = len(conflict)
    F["ECG_unique_subjects"] = len({s for s, j in seen})
    for (s, j), t in seen.items():
        if (s, j) not in conflict and (keep is None or s in keep):
            by[s].append((t, j))
    for s, ls in by.items():
        one = {}
        for t, j in sorted(ls):
            one.setdefault(t, j)
        F["ECG_extra_same_time_in_load"] += len(ls) - len(one)
        by[s] = list(one.items())
    return by


def previous(ls, t, window):
    ix = bisect.bisect_left(ls, (t,))
    if ix and ls[ix - 1][0] >= t - TD(hours=window):
        return ls[ix - 1]


def history(ls, t):
    a = bisect.bisect_left(ls, t - TD(days=365))
    b = bisect.bisect_right(ls, t - TD(days=30))
    return a, b


def historical_pool(echoes, alltimes, ecgs, patients, wh):
    pair = []
    st = Counter()
    for s, es in echoes.items():
        if not es:
            continue
        ts = [e.t for e in es]
        raw = alltimes[s]
        logs = ecgs.get(s, ())
        first = any_pair = False
        for e in es:
            age, sex = None, None
            if patients is not None:
                if s not in patients:
                    st["unlinked_TTE"] += 1
                    continue
                ag, yr, sex = patients[s]
                age = ag + e.t.year - yr
                if age < 18:
                    st["under18_TTE"] += 1
                    continue
            st["eligible_TTE_before_ECG"] += 1
            q = previous(logs, e.t, wh)
            ix = bisect.bisect_left(logs, (e.t,))
            if ix < len(logs) and logs[ix][0] == e.t:
                st["simultaneous_ECG_TTE"] += 1
            if not q:
                continue
            st["current_TTE_with_ECG"] += 1
            if not any_pair:
                st["unique_current_TTE_with_ECG"] += 1
                any_pair = True
            a, b = history(ts, e.t)
            u, v = history(raw, e.t)
            pre = es[b - 1] if b > a else None
            old = previous(logs, pre.t, wh) if pre else None
            rec = dict(
                s=s,
                e=e,
                p=pre,
                q=q,
                old=old,
                n=b - a,
                nraw=v - u,
                anybefore=bisect.bisect_left(raw, e.t),
                recent=bisect.bisect_left(raw, e.t) - v,
                age=age,
                sex=sex,
                hours=(e.t - q[0]).total_seconds() / 3600,
            )
            if pre and not first:
                rec["days"] = (e.t - pre.t).total_seconds() / 86400
                rec["switch"] = pre.method != e.method
                pair.append(rec)
                first = True
            # continue counting all studies; no replacement of either selected person
    return pair, st


af = re.compile(r"\b(?:atrial fib(?:rillation)?|a[- ]?fib|afib|atrial flutter|a[- ]?flutter)\b")
pv = re.compile(
    r"\b(?:pvcs?|vpcs?|premature ventricular|ventricular premature|ventricular ectop\w*)\b"
)
pa = re.compile(r"\b(?:pacemaker|pac(?:ed|ing)|dual.chamber pacing|ventricular pac\w+)\b")


def mm(fn, target, index=None):
    out = {}
    conflict = set()
    disagree = set()
    consistent = set()
    if fn:
        for r, i in rows(fn, "subject_id study_id ecg_time rr_interval report_0"):
            key = uid(r[i["subject_id"]]), uid(r[i["study_id"]])
            if index is not None and key in index:
                tm = stamp(r[i["ecg_time"]])
                if tm == index[key]:
                    consistent.add(key)
                else:
                    disagree.add(key)
            if key not in target:
                continue
            if stamp(r[i["ecg_time"]]) != target[key]:
                F["MM_time_discordant"] += 1
                continue
            rr = num(r[i["rr_interval"]])
            hr = 60000 / rr if rr and 200 <= rr <= 3000 else None
            text = " ".join(
                clean(r[i["report_" + str(j)]]) for j in range(18) if "report_" + str(j) in i
            ).strip()
            text = re.sub(r"wandering (?:atrial )?pacemaker", "wandering rhythm", text)
            data = (hr,) + tuple(int(bool(p.search(text))) if text else None for p in (af, pv, pa))
            if key in out and out[key] != data:
                conflict.add(key)
            out[key] = data
    for k in conflict | disagree:
        out.pop(k, None)
    F["MM_missing_selected_keys"] = len(target) - len(out)
    F["MM_conflicting_keys"] = len(conflict)
    return out, consistent - disagree - conflict, disagree


def demo(fn):
    if not fn:
        return None
    a = {}
    for r, i in rows(fn, "subject_id anchor_age anchor_year gender"):
        s = uid(r[i["subject_id"]])
        if s in a:
            raise ValueError("duplicate patient key")
        a[s] = (int(r[i["anchor_age"]]), int(r[i["anchor_year"]]), clean(r[i["gender"]]).upper())
    return a


def stays(fn, kind, eligible):
    if not fn:
        return None
    out = defaultdict(list)
    x, y, j = (
        ("admittime", "dischtime", "hadm_id") if kind == "adm" else ("intime", "outtime", "stay_id")
    )
    for r, i in rows(fn, "subject_id " + x + " " + y + " " + j):
        s = uid(r[i["subject_id"]])
        if s not in eligible:
            continue
        t, b = stamp(r[i[x]]), stamp(r[i[y]])
        if not t or not b or t >= b:
            F[kind + "_invalid_intervals"] += 1
            continue
        key = uid(r[i[j]])
        hadm = r[i["hadm_id"]].strip() if "hadm_id" in i else ""
        out[s].append((t, b, key, hadm))
    return out


def hit(table, s, t):
    if table is None:
        return None
    return [z for z in table.get(s, ()) if z[0] <= t < z[1]]


def setting(h):
    for name, arr in zip(("ICU", "ED", "ward"), h):
        if arr:
            return name
    return "unlinked" if all(x is not None for x in h) else "incomplete"


def extras(rec, db, meas, tri):
    s = rec["s"]
    t, j = rec["q"]
    u = rec["e"].t
    a = [hit(z, s, t) for z in db]
    b = [hit(z, s, u) for z in db]
    rec["ecgsite"] = setting(a)
    rec["ttesite"] = setting(b)
    for k, h in (("ecg", a), ("tte", b)):
        for v, g in zip(("ICU", "ED", "adm"), h):
            rec[k + "_" + v] = None if g is None else int(bool(g))
    rec["same"] = (
        None
        if db[2] is None or any(len(g[2]) > 1 for g in (a, b))
        else int(bool(a[2] and b[2] and a[2][0][2] == b[2][0][2]))
    )
    rec["ED_to_admission"] = (
        None
        if db[1] is None or db[2] is None or len(a[1]) > 1 or len(b[2]) > 1
        else int(bool(a[1] and b[2] and a[1][0][3] and a[1][0][3] == b[2][0][3]))
    )
    rec["prior_adm"] = (
        None
        if db[2] is None
        else sum(t - TD(days=365) <= z[0] < t and z[1] <= t for z in db[2].get(s, ()))
    )
    rec["acuity"] = tri.get((s, a[1][0][2])) if a[1] and len(a[1]) == 1 else None
    rec["hr"], rec["af"], rec["pvc"], rec["paced"] = meas.get((s, j), (None,) * 4)
    rec["female"] = 1 if rec["sex"] == "F" else 0 if rec["sex"] == "M" else None
    rec["EF"] = (rec["e"].lo + rec["e"].hi) / 2
    rec["width"] = rec["e"].hi - rec["e"].lo
    rec["EFbin"] = math.floor(rec["EF"] / 2.5)
    rec["matched_method"] = rec["e"].method
    rec["nearclock"] = int(rec["hours"] <= 1)
''',
    'cohort/cohort.py': r'''"""Select the first qualifying ECG per adult and preserve the original batch membership."""

import os, sys, hashlib, pickle, json, csv, bisect
from pathlib import Path
from collections import Counter
import clinical_records as m

base = Path(os.environ["MIMIC_ROOT"])
ecg = base / "MIMIC-IV-ECG-1.0"
store = ecg / "deployment_inputs"
echo = base / "MIMIC-IV-Echo-1.0.1" / "structured-measurement.csv.gz"
hosp = base / "MIMIC4_Data" / "hosp"
icu = hosp.parent / "icu" / "icustays.csv.gz"
ed = base / "mimic-iv-ed-2.2" / "ed" / "edstays.csv.gz"


def digest(s, seed=20261228):
    return hashlib.sha256(f"{s}|{seed}".encode()).hexdigest()


def save(name, x):
    tmp = store / (name + ".tmp")
    with tmp.open("wb") as f:
        pickle.dump(x, f, protocol=5)
    tmp.replace(store / name)


def get(name):
    with (store / name).open("rb") as f:
        return pickle.load(f)


def key(r, k="q"):
    return r["s"], r[k][1]


def main():
    store.mkdir(exist_ok=True)
    with echo.open("rb") as f:
        assert (
            hashlib.file_digest(f, "sha256").hexdigest()
            == "61bb73abd7e1a5c2d4da3a1c0796f56eff8e7d2ec8a7a43c0f3f336f7472d8bc"
        )
    es, ats, *rest = m.echo(echo)
    del rest, es[1]
    demo = m.demo(hosp / "patients.csv.gz")
    ecgs = m.ecg(ecg / "record_list.csv", set(ats))
    # Include co-batched recordings to recover the input seen by the model.
    # Only the first qualifying record in the screen contributes to outcomes.
    a, stats = m.historical_pool(es[0], ats, ecgs, demo, 24)
    b = []
    for s, ls in es[0].items():
        if s not in demo:
            continue
        ag, yr, sex = demo[s]
        for e in ls:
            if ag + e.t.year - yr < 18:
                continue
            q = m.previous(ecgs.get(s, ()), e.t, 24)
            if not q:
                continue
            i, j = m.history([z.t for z in ls], e.t)
            p = ls[j - 1] if j > i else None
            b.append(
                dict(
                    s=s,
                    e=e,
                    q=q,
                    p=p,
                    sex=sex,
                    age=ag + e.t.year - yr,
                    hours=(e.t - q[0]).total_seconds() / 3600,
                    days=(e.t - p.t).total_seconds() / 86400 if p else None,
                    switch=p.method != e.method if p else None,
                )
            )
            break
    assert len(b) == stats["unique_current_TTE_with_ECG"]
    print("Screening records before signal checks", len(b), flush=True)
    assert len(a) == 4349
    del es, ats, ecgs, demo
    save("blinded.pkl", (a, b))
    target = {key(r): r["q"][0] for r in a}
    target.update({key(r, "old"): r["old"][0] for r in a if r["old"]})
    pri = set(target)
    target.update({key(r): r["q"][0] for r in b})
    index = {}
    for r, i in m.rows(ecg / "record_list.csv", "subject_id study_id ecg_time path"):
        k = (int(r[i["subject_id"]]), int(r[i["study_id"]]))
        if k in target and m.stamp(r[i["ecg_time"]]) == target[k]:
            path = r[i["path"]].strip()
            assert m.re.fullmatch(r"files/p\d+/p\d+/s\d+/\d+", path)
            if k in index:
                assert index[k] == path
            index[k] = path
    assert set(index) == set(target)
    ordered = sorted(index, key=lambda k: (k not in pri, digest(k[0]), k[1]))
    tmp = store / "target.tmp"
    tmp.write_text("".join(index[k] + "\n" for k in ordered), encoding="ascii")
    tmp.replace(store / "target.txt")
    print("waveforms targeted", len(ordered), "main+prior", len(pri), flush=True)
    save("index.pkl", (index, target, pri))
    mm, ok, dis = m.mm(ecg / "machine_measurements.csv", target, target)
    eligible = {s for s, j in target}
    db = [
        m.stays(k, kind, eligible)
        for k, kind in [(icu, "icu"), (ed, "ed"), (hosp / "admissions.csv.gz", "adm")]
    ]
    for r in a + b:
        m.extras(r, db, mm, {})
    save("enriched.pkl", (a, b, db, mm, dis))
    print("mm", len(mm), len(ok), len(dis), "site", Counter(r["ecgsite"] for r in a), flush=True)


if __name__ == "__main__":
    main()
''',
    'cohort/fetch.py': r'''"""Fetch only the target manifest from the official PhysioNet origin. Authorised client login required."""

from pathlib import Path
import time, threading, os, sys, collections, concurrent.futures as cf, random, re
import physionet

root = Path(os.environ["MIMIC_ROOT"]) / "MIMIC-IV-ECG-1.0"
local = root / "deployment_inputs"
agent = threading.local()
stop = threading.Event()
pause = 0.0
tally = collections.Counter()
lock = threading.Lock()


def add(why):
    with lock:
        tally[why] += 1


def one(path):
    global pause
    assert re.fullmatch(r"files/p\d+/p\d+/s\d+/\d+", path)
    for ext in (".hea", ".dat"):
        name = path + ext
        out = local / name
        if out.is_file() or (root / name).is_file():
            add("local")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        for i in range(5):
            if stop.is_set():
                return False
            if pause > time.time():
                time.sleep(pause - time.time() + random.random())
            try:
                if not hasattr(agent, "cli"):
                    agent.cli = physionet.PhysioNetClient()
                with agent.cli.session.get(
                    "https://physionet.org/files/mimic-iv-ecg/1.0/" + name,
                    headers={"Accept-Encoding": "identity"},
                    timeout=(12, 60),
                    allow_redirects=False,
                ) as r:
                    if r.status_code == 200:
                        data = r.content
                        if ext == ".hea":
                            assert (
                                100 <= len(data) < 65536
                                and data.split()[0].decode().split("/")[0] == out.stem
                            )
                        else:
                            assert len(data) == 120000
                        tmp = out.with_suffix(ext + ".part")
                        tmp.write_bytes(data)
                        tmp.replace(out)
                        add(ext)
                        break
                    add(str(r.status_code))
                    if r.status_code == 429:
                        pause = time.time() + max(60, int(r.headers.get("Retry-After", "60")))
                    if r.status_code in (401, 403, 302, 301):
                        stop.set()
                        return False
                    if r.status_code == 404:
                        return False
            except Exception as exc:
                add(type(exc).__name__)
            time.sleep(2**i + random.random())
        else:
            return False
    return True


def main():
    while not (local / "target.txt").exists():
        time.sleep(3)
    paths = (local / "target.txt").read_text("ascii").splitlines()
    assert len(paths) == len(set(paths)) and 25000 <= len(paths) < 33000
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    print("requested", len(paths), "workers", n, flush=True)
    t = time.time()
    done = 0
    success = 0
    with cf.ThreadPoolExecutor(n) as pool:
        for i in range(0, len(paths), n * 20):
            for f in cf.as_completed([pool.submit(one, p) for p in paths[i : i + n * 20]]):
                done += 1
                success += int(f.result())
                if done <= 5 or done % 50 == 0:
                    print(
                        "seconds",
                        round(time.time() - t, 1),
                        "processed",
                        done,
                        "complete",
                        success,
                        dict(tally),
                        flush=True,
                    )
                if stop.is_set() or done >= n and success == 0:
                    stop.set()
                    break
            if stop.is_set():
                break
    print("end", done, success, dict(tally), flush=True)
    if success != len(paths):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
''',
    'cohort/models/__init__.py': r'''"""Local-only frozen model runners. No weights are included in the package."""
''',
    'cohort/models/frozen.py': r'''"""Offline inference. No labels or outcome fields are accepted."""

from __future__ import annotations
import io
import json
from multiprocessing import get_context
import numpy as np

from .prepare import checked_bytes
from .spectral import LEADS, _check, _mv, _single, cleaned, groups, mini_ecg, mini_metadata

SL_CUT = 0.197


def _tabular_model():
    # Only the reviewed, SHA-256-pinned public class definition, without Lightning.
    scope = {"__name__": "echonext_official"}
    code = checked_bytes("src/resnet1d_tabular.py")
    exec(compile(code, "resnet1d_tabular.py", "exec"), scope)
    return scope["ResNet1dWithTabular"](
        len_tabular_feature_vector=7, filter_size=16, num_classes=12
    )


def _one(job):
    i, x, fast = job
    clean, info = _single(x, fast=fast)
    return i, clean, info


def _bedside(x, seq, workers, fast):
    work = ((g, _mv(x, g), fast) for g in seq)
    if workers <= 1:
        yield from map(_one, work)
    else:
        # Bounded dispatch and no sharing of the whole cohort with workers.
        with get_context("spawn").Pool(processes=workers) as pool:
            yield from pool.imap(_one, work, chunksize=2)


class FrozenPair:
    """Inputs must be QC-approved, 10-second 500 Hz ECGs in LEADS order."""

    def __init__(self, device="cpu", threads=4):
        import torch

        if threads:
            torch.set_num_threads(threads)
        self.torch = torch
        self.device = torch.device(device)
        if self.device.type == "cuda":
            torch.backends.cudnn.benchmark = False
            torch.backends.cudnn.deterministic = True
            torch.backends.cudnn.allow_tf32 = False
            torch.backends.cuda.matmul.allow_tf32 = False
        cutoff = json.loads(checked_bytes("src/hw_digital_biomarker_final.json"))
        if cutoff["LVEF \u2264 40"]["SL_sens_spec_threshold"] != SL_CUT:
            raise ValueError("HeartWise threshold mismatch")
        self.sl = torch.jit.load(
            io.BytesIO(checked_bytes("sl.pt")), map_location=self.device
        ).eval()
        self.en = _tabular_model()
        state = torch.load(
            io.BytesIO(checked_bytes("mini.pt")), map_location="cpu", weights_only=True
        )["model"]
        self.en.load_state_dict(state, strict=True)
        self.en.to(self.device).eval()
        self.en_limit = json.loads(checked_bytes("src/waveform_normalization_params.json"))
        self.transformer = checked_bytes("src/tabular_transformer.joblib")
        self.counts = tuple(sum(p.numel() for p in m.parameters()) for m in (self.sl, self.en))
        if self.counts != (1459519, 1046080):
            raise ValueError(f"Unexpected parameter counts {self.counts}")

    def _tensor(self, x):
        return self.torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).to(self.device)

    def _sl_forward(self, x):
        inp = self._tensor(x) * (1 / 0.0048)
        y = self.sl(inp)
        if y.shape != (len(x), 1) or not self.torch.isfinite(y).all():
            raise RuntimeError("HeartWise returned an invalid output.")
        return self.torch.sigmoid(y[:, 0]).cpu().numpy()

    def heartwise(
        self,
        mv,
        batch=10000,
        step=32,
        subjects=None,
        seed=20261228,
        audit=None,
        workers=1,
        progress=None,
        fast_singletons=False,
    ):
        """Return probabilities in input order. batch=1 forces singleton preprocessing AND inference.

        For retrospective arms, step controls compute memory only. Pass an empty list as audit
        for local batch logs (including per-ECG scale factors in the bedside arm). Keep it private.
        """
        _check(mv)
        if step < 1 or workers < 1:
            raise ValueError("Expected positive step and workers.")
        n = mv.shape[0]
        out = np.full(n, np.nan, dtype=np.float64)
        seq = groups(n, batch, subjects, seed)
        total = 0
        with self.torch.inference_mode():
            if batch == 1:
                for g, x, info in _bedside(mv, seq, workers, fast_singletons):
                    if audit is not None:
                        audit.append(info)
                    out[g] = self._sl_forward(x)
                    total += 1
                    if progress:
                        progress(total, n)
            else:
                for g in seq:
                    for ix, x in cleaned(mv, g, step=step, audit=audit):
                        out[ix] = self._sl_forward(x)
                        total += len(ix)
                        if progress:
                            progress(total, n)
        if not np.isfinite(out).all() or total != n:
            raise RuntimeError("Incomplete HeartWise pass.")
        return out

    def mini(self, digital, tab, step=32, eligible=None, progress=None):
        """Input digital ADC counts and [male,age,VR,AR,PR,QRS,Bazett QTc].

        Mark ventricular pacing, invalid timing, and poor-quality records ineligible upstream.
        In the first logit, wave + tab + bias = logit. The constant cancels in changes.
        """
        _check(digital)
        n = digital.shape[0]
        if len(tab) != n or step < 1:
            raise ValueError("Input lengths or step invalid.")
        feat, ok = mini_metadata(np.asarray(tab), self.transformer, eligible)
        out = {
            k: np.full(n, np.nan, dtype=np.float64) for k in ("p", "logit", "wave", "tab", "bias")
        }
        rows = np.flatnonzero(ok)
        with self.torch.inference_mode():
            fc = self.en.output
            coefs = fc.weight[0].detach().cpu().numpy().astype(float)
            bias = float(fc.bias[0].item())
            cache = {}

            def save_input(mod, inp):
                cache["fc"] = inp[0]

            hook = fc.register_forward_pre_hook(save_input)
            try:
                for i in range(0, len(rows), step):
                    ix = rows[i : i + step]
                    w = self._tensor(mini_ecg(digital, ix, self.en_limit))
                    z = self._tensor(feat[ix])
                    pred = self.en((w, z))
                    if pred.shape != (len(ix), 12) or not self.torch.isfinite(pred).all():
                        raise RuntimeError("EchoNext-Mini returned invalid logits.")
                    h = cache.pop("fc").detach().cpu().numpy().astype(float)
                    if h.shape[1] != 263 or not np.array_equal(h[:, -7:], feat[ix]):
                        raise RuntimeError("EchoNext-Mini concatenation mismatch.")
                    out["logit"][ix] = pred[:, 0].cpu().numpy()
                    out["p"][ix] = self.torch.sigmoid(pred[:, 0]).cpu().numpy()
                    out["tab"][ix] = h[:, -7:] @ coefs[-7:]
                    out["wave"][ix] = h[:, :-7] @ coefs[:-7]
                    out["bias"][ix] = bias
                    if progress:
                        progress(i + len(ix), len(rows))
            finally:
                hook.remove()
        calc = out["wave"] + out["tab"] + out["bias"]
        np.testing.assert_allclose(calc[ok], out["logit"][ok], rtol=1e-5, atol=1e-5)
        return out
''',
    'cohort/models/prepare.py': r'''"""Fetch *only* public, revision-pinned official files. No clinical data inputs."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "sources.json").read_text(encoding="utf-8-sig"))


def checked_bytes(name):
    data = (HERE / name).read_bytes()
    _verify(name, data)
    return data


def _verify(name, data):
    entry = LOCK[name]
    if len(data) != entry["size"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError(f"Digest mismatch for {name}. Check the source version.")


def ensure(name, online_check=False):
    import requests

    dest = HERE / name
    existing = dest.exists()
    if existing:
        checked_bytes(name)
        if not online_check:
            return name, "verified locally"
    target = LOCK[name]["url"]
    if not target.startswith(("https://raw.githubusercontent.com/", "https://huggingface.co/")):
        raise ValueError("Unexpected public host")
    for n in range(4):
        try:
            r = requests.get(target, timeout=(15, 90))
            r.raise_for_status()
            data = r.content
            break
        except requests.RequestException:
            if n == 3:
                raise RuntimeError("Could not fetch " + name) from None
            time.sleep(2**n)
    _verify(name, data)
    if not existing:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(data)
        checked_bytes(name)
    return name, "verified against pinned URL"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--online-check",
        action="store_true",
        help="Re-download for comparison. Installed files are never overwritten.",
    )
    parser.add_argument("--check-only", action="store_true", help="Offline verification")
    a = parser.parse_args()
    if a.check_only:
        for name in LOCK:
            checked_bytes(name)
            print(name, "OK")
    else:
        with ThreadPoolExecutor(4) as pool:
            for name, outcome in pool.map(lambda k: ensure(k, a.online_check), LOCK):
                print(name, outcome, flush=True)
''',
    'cohort/models/sources.json': r'''{
  "sl.pt": {
    "url": "https://huggingface.co/heartwise/EfficientNetV2_LVEF_equal_under_40/resolve/973b356566b0397283fe5741b70342d1275d6016/lvef_under_equal_40.pt",
    "sha256": "605cabad817067c225602e70158b15a65a5bfdd8fc94fdec1f54fc3c228541e8",
    "size": 7154109
  },
  "mini.pt": {
    "url": "https://raw.githubusercontent.com/PierreElias/IntroECG/15233e9392e9dc10c136a5624abf10199207bce9/7-EchoNext%20Minimodel/models/echonext_multilabel_minimodel/weights.pt",
    "sha256": "aac57aad0ec9763021c6264e89c74e3d78f8b711159b1880e5bd4515d5e21cd6",
    "size": 4272845
  },
  "src/hw_ecg_signal_processor.py": {
    "url": "https://raw.githubusercontent.com/HeartWise-AI/DeepECG_Docker/59ebac74eb13096e711fe7605658b7b7d66cf7b0/utils/ecg_signal_processor.py",
    "sha256": "66413251354a78ab84edbb94c847c01db92c5a764a65e2a3077e24f0951d01fb",
    "size": 12885
  },
  "src/hw_constants.py": {
    "url": "https://raw.githubusercontent.com/HeartWise-AI/DeepECG_Docker/59ebac74eb13096e711fe7605658b7b7d66cf7b0/utils/constants.py",
    "sha256": "5143270f19882d4bcccc6d948df75176f2b4e55a9ea94fc6e53c1693b5f579ad",
    "size": 16765
  },
  "src/hw_analysis_pipeline.py": {
    "url": "https://raw.githubusercontent.com/HeartWise-AI/DeepECG_Docker/59ebac74eb13096e711fe7605658b7b7d66cf7b0/utils/analysis_pipeline.py",
    "sha256": "5b5453846e18731b09c3c2e9c5e152ac815d92b7b83d2ef2d215a53b8ba4560e",
    "size": 32137
  },
  "src/hw_efficientnet_wrapper.py": {
    "url": "https://raw.githubusercontent.com/HeartWise-AI/DeepECG_Docker/59ebac74eb13096e711fe7605658b7b7d66cf7b0/models/efficientnet_wrapper.py",
    "sha256": "ccf11172f68951ce51b73f0a8a9a7e18c9e535cd6797af10e1dfca92de57efff",
    "size": 3032
  },
  "src/hw_digital_biomarker_final.json": {
    "url": "https://raw.githubusercontent.com/HeartWise-AI/DeepECG_Docker/59ebac74eb13096e711fe7605658b7b7d66cf7b0/thresholds/digital_biomarker_final.json",
    "sha256": "2150ea5780960c42a014c3a97b1bef442dfa03e82493548d386c40758f234495",
    "size": 474
  },
  "src/preprocess.py": {
    "url": "https://raw.githubusercontent.com/PierreElias/IntroECG/15233e9392e9dc10c136a5624abf10199207bce9/7-EchoNext%20Minimodel/preprocess.py",
    "sha256": "35a2644e60dec56f482081c7d3292709d7d4ba98203bee7e687f1f6622330d63",
    "size": 7244
  },
  "src/parse_xml.py": {
    "url": "https://raw.githubusercontent.com/PierreElias/IntroECG/15233e9392e9dc10c136a5624abf10199207bce9/7-EchoNext%20Minimodel/parse_xml.py",
    "sha256": "9368d1c26b1a3b475a0631d570aa329a9797793aa85f4a423715da64ba2fa088",
    "size": 9979
  },
  "src/resnet1d_tabular.py": {
    "url": "https://raw.githubusercontent.com/PierreElias/IntroECG/15233e9392e9dc10c136a5624abf10199207bce9/7-EchoNext%20Minimodel/cradlenet/models/resnet1d_tabular.py",
    "sha256": "6539e16953f231fe964957464d49d11fec529fc95dbaf845a2721e69e9328d39",
    "size": 4852
  },
  "src/ecg_tabular.py": {
    "url": "https://raw.githubusercontent.com/PierreElias/IntroECG/15233e9392e9dc10c136a5624abf10199207bce9/7-EchoNext%20Minimodel/cradlenet/scripts/inference/ecg_tabular.py",
    "sha256": "ce91cc96d87560e42a1d02a3cccca619a7f4075dd4bb07d8504cf5b1693142e5",
    "size": 4326
  },
  "src/tabular_transformer.joblib": {
    "url": "https://raw.githubusercontent.com/PierreElias/IntroECG/15233e9392e9dc10c136a5624abf10199207bce9/7-EchoNext%20Minimodel/models/echonext_multilabel_minimodel/tabular_transformer.joblib",
    "sha256": "495386a8f6555addc8ddfb257a7364d062c4ecc553246d34fc1242ab91b74b59",
    "size": 1501
  },
  "src/waveform_normalization_params.json": {
    "url": "https://raw.githubusercontent.com/PierreElias/IntroECG/15233e9392e9dc10c136a5624abf10199207bce9/7-EchoNext%20Minimodel/models/echonext_multilabel_minimodel/waveform_normalization_params.json",
    "sha256": "f3fc58aa37984bb58c7d47aa73f7a623c40fe0fd13f4c1ba4e1de050a53c2b1c",
    "size": 1128
  }
}
''',
    'cohort/models/spectral.py': r'''"""Batched FFT and median implementations. See pinned reference comparisons in synthetic.py."""

from __future__ import annotations
import hashlib
from functools import lru_cache
import numpy as np
from scipy.signal import medfilt
from statsmodels.nonparametric.smoothers_lowess import lowess
import bottleneck as bn

LEADS = ("I", "II", "III", "aVR", "aVL", "aVF", *(f"V{i}" for i in range(1, 7)))
FREQ = np.fft.fftfreq(2500, 1 / 250)
TARGET = 3.003154


def _check(x):
    if len(x.shape) != 3 or x.shape[1:] != (12, 5000):
        raise ValueError("Input needs 12 ordered leads x 5000 samples per ECG at 500 Hz.")


def groups(n, batch, subjects=None, seed=20261228):
    """Preserve subject pairs when possible. Within subject, preserve input order."""
    if not 1 <= batch <= 10000:
        raise ValueError("Batch size must be between 1 and 10000.")
    if subjects is None:
        for i in range(0, n, batch):
            yield np.arange(i, min(n, i + batch))
        return
    if len(subjects) != n:
        raise ValueError("Expected one subject per input.")
    by_subject = {}
    for i, v in enumerate(subjects):
        if v is None or str(v).lower() in ("", "nan", "none", "<na>"):
            raise ValueError("Missing subject")
        by_subject.setdefault(str(v), []).append(i)
    held = []
    for s in sorted(by_subject, key=lambda x: hashlib.sha256(f"{x}|{seed}".encode()).digest()):
        rows = by_subject[s]
        if batch == 1:
            for i in rows:
                yield np.array([i])
            continue
        if len(rows) > batch:
            raise ValueError("Patient pair will not fit in batch.")
        if len(held) + len(rows) > batch:
            yield np.asarray(held)
            held = []
        held.extend(rows)
    if held:
        yield np.asarray(held)


def _mv(x, idx):
    arr = np.asarray(x[idx, :, ::2], dtype=np.float32)
    if not np.isfinite(arr).all():
        raise ValueError("Non-finite signal after QC")
    return arr


def _scaled(x, factor):
    # Upstream scale_ecg_signals applies its FFT to the last axis of [time, lead].
    tmp = np.fft.fft(np.ascontiguousarray(x.swapaxes(-1, -2)), axis=-1)
    return np.ascontiguousarray(
        np.fft.ifft(tmp * factor, axis=-1).real.swapaxes(-1, -2), dtype=np.float32
    )


def _peaks(mag):
    # Candidate pruning uses the lowest possible (harmonic) threshold. Decisions
    # are still ordered as in the reference nested loop, including repeated hits.
    sub = FREQ >= 20
    freq = FREQ[sub]
    windows = np.lib.stride_tricks.sliding_window_view(mag[sub], 50)
    mu, sd = windows.mean(1), windows.std(1)
    weak = windows > (mu + (5 * 0.65) * sd)[:, None]
    strong = windows > (mu + 5 * sd)[:, None]
    hits = []
    harmonics = np.zeros(len(freq), bool)
    marked = set()
    for row, col in zip(*weak.nonzero()):
        i = row + col
        if strong[row, col] or harmonics[i]:
            hits.append(i)
            if i not in marked:
                marked.add(i)
                for mult in (2, 3, 4):
                    harmonics |= np.isclose(freq, freq[i] * mult, rtol=0.05)
    if not hits:
        return []
    values = freq[hits]
    regions = np.split(values, np.flatnonzero(np.diff(values) > 1) + 1)
    return [(r[0], r[-1]) for r in regions]


@lru_cache(None)
def _grid():
    x = np.fft.fftfreq(2500, 1 / 250)
    x = x[x >= 30]
    k = int(0.1 * len(x) + 1e-10)
    start = np.searchsorted((x[:-k] + x[k:]) * 0.5, x)
    ix = start[:, None] + np.arange(k)
    mat = x[ix]
    rad = np.maximum(x - mat[:, 0], mat[:, -1] - x)
    s = np.abs(mat - x[:, None]) / rad[:, None]
    q = 1 - (s * s * s)
    return x, ix, mat, q * q * q


def _ordered_sum(a):
    return np.add.accumulate(a, axis=1, out=a)[:, -1:]


def _smooth_fixed_grid(y):
    """Vectorize the same 4 LOWESS fits on the fixed 30.0–124.9 Hz grid.

    Statsmodels uses a tri-cube kernel, bisquare residual weights, and ordered
    moments. Maintain its summation order. Check against the library before use.
    """
    x, ix, mat, base = _grid()
    y = np.asarray(y, dtype=np.float64)
    yy = y[ix]
    v = np.ones_like(y)
    for i in range(4):
        w = base * v[ix]
        ok = np.sum(w > 1e-12, axis=1) >= 2
        den = w.sum(1)
        den[~ok] = 1
        w /= den[:, None]
        mx = _ordered_sum(w * mat)
        dx = mat - mx
        denom = np.maximum(_ordered_sum(w * (dx * dx)), 1e-12)
        p = w * (1 + (x[:, None] - mx) * dx / denom)
        fit = _ordered_sum(p * yy).ravel()
        fit[~ok] = y[~ok]
        if i == 3:
            return fit
        d = np.abs(y - fit)
        mid = np.median(d)
        t = np.minimum(d / (6 * mid), 1) if mid else (d > 0).astype(float)
        u = 1 - t * t
        v = u * u


@lru_cache(None)
def _fast_ok():
    """Retain statsmodels as a fallback on other builds or processor types."""
    x = _grid()[0]
    rng = np.random.default_rng(20261228)
    for y in (rng.normal(size=len(x)), rng.integers(0, 5, len(x)), np.zeros_like(x)):
        q = medfilt(y, 5)
        expected = lowess(q, x, frac=0.1, return_sorted=False)
        if not np.array_equal(_smooth_fixed_grid(q), expected):
            return False
    return True


def _bands(mag, peaks, fast=False):
    sel = FREQ >= 30
    x, y = FREQ[sel], mag[sel]
    med = medfilt(y, 5)
    z = (
        _smooth_fixed_grid(med)
        if fast and _fast_ok()
        else lowess(med, x, frac=0.1, return_sorted=False)
    )
    cross = np.flatnonzero(
        ((y[:-1] < z[:-1]) & (y[1:] > z[1:])) | ((y[:-1] > z[:-1]) & (y[1:] < z[1:]))
    )
    result = []
    for lo, hi in peaks:
        mid = np.argmin(np.abs(x - (lo + hi) / 2))
        k = np.searchsorted(cross, mid)
        left = x[cross[k - 1] + 1] if k else lo
        right = x[cross[k]] if k < len(cross) else hi
        result.append((left - 1, right + 1))
    return result


def _flatten(x, bands):
    """Interpolate FFT magnitudes, preserving phase and negative bins."""
    if not any(bands):
        return x
    a = np.fft.fft(x, axis=-1)
    m, phase = np.abs(a), np.angle(a)
    pos = FREQ[:1250]
    for j, ranges in enumerate(bands):
        for lo, hi in set(ranges):
            l = max(0, np.searchsorted(pos, lo))
            r = min(1249, np.searchsorted(pos, hi, side="right") - 1)
            if l >= r:
                continue
            # Match scipy.interpolate.interp1d defaults on float32 magnitudes.
            b = np.arange(l, r + 1)
            y0 = m[:, j, l : l + 1]
            slope = (m[:, j, r : r + 1] - y0) / (pos[r] - pos[l])
            interp = slope * (pos[b] - pos[l]) + y0
            for ii in (b, -b) if l > 0 else (b,):
                a[:, j, ii] = interp * np.exp(1j * phase[:, j, ii])
    return np.ascontiguousarray(np.fft.ifft(a, axis=-1).real, dtype=np.float32)


def _summary(factor, peaks, bands, n):
    return {
        "n": int(n),
        "scale": float(factor),
        "peaks_hz": np.asarray(peaks).tolist(),
        "bands_hz": {name: np.asarray(b).tolist() for name, b in zip(LEADS, bands)},
    }


def _power(x):
    avg = np.abs(np.fft.fft(x, axis=-1)).mean(axis=0).mean()
    if not (np.isfinite(avg) and avg > 0):
        raise ValueError("Invalid lead I spectrum")
    return TARGET / avg


def _single(x, fast=False):
    factor = _power(x[:, 0])
    x = _scaled(x, factor)
    mag = np.abs(np.fft.fft(x, axis=-1))[0]
    peaks = _peaks(mag[0])
    bands = [_bands(m, peaks, fast=fast) if peaks else [] for m in mag]
    return _flatten(x, bands), _summary(factor, peaks, bands, 1)


def cleaned(x, idx, step=32, audit=None):
    """Compute cohort FFT summaries with bounded memory, then clean step at a time."""
    _check(x)
    n = len(idx)
    nstep = min(step, 64)
    # One lead and its magnitudes would be sizeable at 10k. Transform in chunks.
    mag = np.empty((n, 2500), np.float32)
    for i in range(0, n, nstep):
        v = np.asarray(x[idx[i : i + nstep], 0, ::2], dtype=np.float32)
        mag[i : i + nstep] = np.abs(np.fft.fft(v, axis=-1))
    avg = mag.mean(0).mean()
    del mag
    if not (np.isfinite(avg) and avg > 0):
        raise ValueError("Invalid lead I spectrum")
    factor = TARGET / avg
    # Running sums preserve float32 accumulation order across step boundaries.
    s = np.zeros((1, 12, 2500), dtype=np.float32)
    for i in range(0, n, nstep):
        a = _scaled(_mv(x, idx[i : i + nstep]), factor)
        m = np.abs(np.fft.fft(a, axis=-1))
        m[0] += s[0]
        s[0] = np.add.accumulate(m, axis=0, out=m)[-1]
    means = s[0] / n
    peaks = _peaks(means[0])
    bands = [_bands(m, peaks) if peaks else [] for m in means]
    if audit is not None:
        audit.append(_summary(factor, peaks, bands, n))
    for i in range(0, n, step):
        ix = idx[i : i + step]
        yield ix, _flatten(_scaled(_mv(x, ix), factor), bands)


def _median(x, k):
    z = np.pad(x, ((0, 0), (0, 0), (k // 2, k // 2)), mode="constant")
    return bn.move_median(z, window=k, axis=-1)[..., k - 1 :]


def mini_ecg(digital, idx, limit):
    _check(digital)
    z = np.asarray(digital[idx, :, ::2], dtype=np.float64)
    if not np.isfinite(z).all():
        raise ValueError("Invalid raw ECG")
    z -= _median(_median(z, 51), 151)
    low, high, mu, sd = (
        np.asarray(limit[k])[:, None] for k in ("lowerbound", "upperbound", "mean", "std")
    )
    z = (np.clip(z, low, high) - mu) / sd
    return np.ascontiguousarray(z.transpose(0, 2, 1)[:, None], dtype=np.float32)


def mini_metadata(tab, file_bytes, eligible=None):
    if len(tab.shape) != 2 or tab.shape[1] != 7:
        raise ValueError("Expected columns male, age, ventricular_rate, atrial_rate, PR, QRS, QTc")
    a = np.array(tab, dtype=np.float64, copy=True)
    a[~np.isfinite(a) | (a == 29999)] = np.nan
    a[:, 2:][a[:, 2:] <= 0] = np.nan
    valid = np.isin(a[:, 0], [0, 1]) & (a[:, 1] >= 18) & (a[:, 2] >= 30) & (a[:, 2] <= 200)
    if eligible is not None:
        q = np.asarray(eligible)
        if q.dtype != np.bool_ or q.shape != valid.shape:
            raise ValueError("Eligibility must be a Boolean vector with one element per ECG.")
        valid &= q

    # The six little-endian doubles for each statistic come directly from the
    # digest-verified official pipeline. No pickle/joblib code is deserialized.
    def floats(name):
        offset = file_bytes.index(b"ub", file_bytes.index(name)) + 2
        return np.frombuffer(file_bytes, dtype="<f8", count=6, offset=offset)

    mean, sd, imputation = map(floats, [b"mean_", b"scale_", b"statistics_"])
    if not np.all((sd > 0) & np.isfinite(mean + sd + imputation)):
        raise ValueError("Unexpected tabular transformer structure.")
    a[:, 3:5] = np.nan_to_num(a[:, 3:5], nan=0.0)
    x = (a[:, 1:] - mean) / sd
    a[:, 1:] = np.where(np.isfinite(x), x, imputation)
    return a.astype(np.float32), valid
''',
    'cohort/models/synthetic.py': r'''"""Synthetic-only cross-checks. Run from the cohort directory with python -m models.synthetic."""

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import contextlib
import io
import json
import logging
from pathlib import Path
import platform
import tempfile
import time
from typing import Tuple, List
from importlib.metadata import version

import numpy as np
import pandas as pd
import scipy
import scipy.signal
from scipy.interpolate import interp1d
from scipy.signal import medfilt
from statsmodels.nonparametric.smoothers_lowess import lowess

from .frozen import FrozenPair
from .prepare import checked_bytes, LOCK
from .spectral import _single, _fast_ok, _scaled, _power, cleaned, groups, mini_ecg, mini_metadata

logger = logging.getLogger("synthetic")


def tqdm(x):
    return x


def _definitions(path, names):
    # Run reviewed, pinned upstream definitions in isolation, without Docker/Lightning.
    root = ast.parse(checked_bytes("src/" + path))
    defs = [
        node
        for node in root.body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names
    ]
    assert len(defs) == len(names)
    ns = dict(globals())
    exec(compile(ast.Module(body=defs, type_ignores=[]), path, "exec"), ns)
    return ns


def reference_heartwise(x, out):
    official = _definitions("hw_ecg_signal_processor.py", ["ECGSignalProcessor"])[
        "ECGSignalProcessor"
    ]()
    raw = x[:, :, ::2].transpose(0, 2, 1).copy()
    data = pd.DataFrame({"ecg_path": np.arange(len(raw)), "ecg_signal": list(raw)})
    scaled = official.scale_ecg_signals(data, 3.003154)
    y = np.stack(scaled["ecg_signal"]).transpose(0, 2, 1).copy()
    a = _scaled(x[:, :, ::2], _power(x[:, 0, ::2]))
    out["scale_max_abs"] = float(np.max(np.abs(y - a)))
    np.testing.assert_allclose(a, y, atol=1e-7, rtol=1e-6)
    # Record the intermediate detections without performing them twice.
    peaks, bands = [], []
    detect = official.detect_peaks_with_sliding_window
    widen = official.widen_ranges

    def detector(*args, **kwargs):
        peaks.extend(detect(*args, **kwargs))
        return peaks.copy()

    def widener(*args, **kwargs):
        q = widen(*args, **kwargs)
        bands.append(q)
        return q

    official.detect_peaks_with_sliding_window = detector
    official.widen_ranges = widener
    gold = official.clean_and_process_ecg_leads(scaled, max_workers=2)
    gold = np.stack(gold["ecg_signal"]).transpose(0, 2, 1).copy().astype(np.float32)
    logs = []
    got = np.concatenate([block for _, block in cleaned(x, np.arange(len(x)), step=3, audit=logs)])
    np.testing.assert_array_equal(peaks, logs[0]["peaks_hz"])
    if peaks:
        np.testing.assert_array_equal(bands, list(logs[0]["bands_hz"].values()))
    out.update(
        peak_count=len(peaks), bands_match=True, cleaning_max_abs=float(np.max(np.abs(got - gold)))
    )
    np.testing.assert_allclose(got, gold, atol=1e-6, rtol=1e-6)
    return gold


def reference_mini(raw, pair, out):
    remove = _definitions("parse_xml.py", ["baseline_wander_removal"])["baseline_wander_removal"]
    normalize = _definitions(
        "preprocess.py", ["reshape_array", "per_lead_truncation_normalization"]
    )
    z = np.stack([remove(x[:, ::2].astype(float)) for x in raw])
    with contextlib.redirect_stdout(io.StringIO()):
        val = normalize["per_lead_truncation_normalization"](z, pair.en_limit).astype(np.float32)
    got = mini_ecg(raw, np.arange(len(raw)), pair.en_limit)
    np.testing.assert_array_equal(val, got)
    out["mini_input_max_abs"] = float(np.max(np.abs(got - val)))
    return val


def sample(n):
    rng = np.random.default_rng(20261228)
    t = np.arange(5000) / 500
    x = rng.normal(0, 0.09, (n, 12, len(t))) + np.sin(2 * np.pi * 1.3 * t) * 0.15
    # Include a high-frequency peak near the upper edge to exercise LOWESS and interpolation.
    x += np.sin(2 * np.pi * 124.8 * t) * 0.08
    return x.astype(np.float32)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    start = time.monotonic()
    for k in LOCK:
        checked_bytes(k)
    model = FrozenPair(device=args.device)
    torch = model.torch
    out = {
        "type": "synthetic_only",
        "python": platform.python_version(),
        "device": str(model.device),
        "versions": {
            k: version(k) for k in ("numpy", "pandas", "bottleneck", "scipy", "statsmodels")
        },
        "torch": torch.__version__,
        "parameters": list(model.counts),
        "locked_files": len(LOCK),
    }
    x = sample(8)
    data = (x * 220).round().astype(np.int16)
    tab = np.array(
        [
            [
                i % 2,
                55 + i,
                79 - i,
                np.nan if i == 0 else 72,
                np.nan if i == 1 else 156,
                np.nan if i == 2 else 93,
                np.nan if i == 3 else 440,
            ]
            for i in range(len(x))
        ]
    )
    # Published training medians and raw-zero substitutions.
    z, ok = mini_metadata(tab, model.transformer)
    assert ok.all()
    np.testing.assert_allclose(
        [z[0, 3], z[1, 4], z[2, 5], z[3, 6]],
        [
            -89.22718178682304 / 44.435355754236824,
            -142.8808416695412 / 57.740987114393675,
            -0.2198817475482361,
            -0.09677038366274254,
        ],
        rtol=1e-6,
    )
    gold = reference_heartwise(x, out)
    assert out["peak_count"] > 0
    val = reference_mini(data, model, out)
    with torch.inference_mode():
        p = torch.as_tensor(gold, device=model.device)
        p *= 1 / 0.0048
        sl = torch.sigmoid(model.sl(p)).cpu().numpy().ravel()
        logit = model.en(
            (torch.as_tensor(val, device=model.device), torch.as_tensor(z, device=model.device))
        )
        assert logit.shape == (len(x), 12)
        mini = torch.sigmoid(logit[:, 0]).cpu().numpy()
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "synthetic.npy"
        np.save(path, x)
        mm = np.load(path, mmap_mode="r", allow_pickle=False)
        pred = model.heartwise(mm)
        del mm
    second = model.heartwise(x)
    np.testing.assert_array_equal(pred, second)
    np.testing.assert_allclose(pred, sl, atol=2e-6, rtol=1e-5)
    res = model.mini(data, tab)
    np.testing.assert_allclose(res["p"], mini, atol=2e-6, rtol=1e-5)
    np.testing.assert_array_equal(res["p"], model.mini(data, tab)["p"])
    err = res["logit"] - res["tab"] - res["wave"] - res["bias"]
    out.update(
        heartwise_probability_max_abs=float(np.max(np.abs(pred - sl))),
        mini_probability_max_abs=float(np.max(np.abs(res["p"] - mini))),
        mini_additivity_max_abs=float(np.max(np.abs(err))),
        repeats_identical=True,
    )
    incomplete = tab.copy()
    incomplete[[0, 1, 2], [0, 1, 2]] = np.nan
    partial = model.mini(data, incomplete, eligible=(np.arange(8) != 3))
    np.testing.assert_array_equal(np.isfinite(partial["p"]), np.arange(8) >= 4)
    # Pairs may straddle an ordinary chunk boundary, but never a biological batch.
    sub = np.array([3, 5, 4, 6, 5, 3, 7, 7])
    bins = list(groups(len(x), 3, sub))
    assert all(sum(s in sub[b] for b in bins) == 1 for s in sub)
    assert np.array_equal(np.sort(np.concatenate(bins)), np.arange(8))
    out["singleton_lowess_vectorized"] = _fast_ok()
    xx = x[:1]
    single, info = _single(xx[:, :, ::2], fast=True)
    reference = []
    official_single = list(cleaned(xx, np.array([0]), audit=reference))[0][1]
    assert reference[0] == info
    np.testing.assert_array_equal(official_single, single)
    out["singleton_input_max_abs"] = float(np.max(np.abs(official_single - single)))
    singly = model.heartwise(x[:3], batch=1, workers=args.workers, fast_singletons=True)
    out["singleton_workers_tested"] = args.workers
    solo = model.heartwise(x[:1], batch=1)[0]
    np.testing.assert_allclose(singly[0], solo, atol=1e-6)
    changed = x.copy()
    changed[1:] *= 2
    drift = abs(model.heartwise(changed)[0] - pred[0])
    out.update(
        tabular_exclusions_verified=True,
        pairs_preserved=True,
        memmap_verified=True,
        singleton_independent=True,
        synthetic_drift_first_of_eight=float(drift),
        elapsed_s=round(time.monotonic() - start, 2),
    )
    payload = json.dumps(out, ensure_ascii=False, indent=2)
    print(payload)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
''',
    'cohort/repair.py': r'''"""Complete only missing target pairs. Never replace a file when the local copy exists."""

import sys
from zip_target import manifest, cache, local, root, fetch


def repair(end):
    def absent(s):
        return any(
            not (local / (s + t)).exists() and not (root / (s + t)).exists()
            for t in (".hea", ".dat")
        )

    pending = [i for i, x in enumerate(manifest[:end]) if absent(x)]
    print("Incomplete pairs", len(pending), flush=True)
    if len(pending) > 200:
        raise RuntimeError("Run standard acquisition before repair.")
    if pending:
        import zip_target as zt

        zt.manifest = [manifest[i] for i in pending]
        fetch(3)
        gap = sum(absent(manifest[i]) for i in pending)
        if gap:
            from fetch import one

            for i in pending:
                if absent(manifest[i]):
                    one(manifest[i])
        left = sum(absent(x) for x in manifest[:end])
        print("Final missing pairs", left, flush=True)
        if left:
            raise RuntimeError("Unresolved missing targets")


if __name__ == "__main__":
    repair(int(sys.argv[1]) if len(sys.argv) > 1 else len(manifest))
''',
    'cohort/signals.py': r'''"""Local, blinded technical gate independent of patient scores and EF labels."""

from cohort import Counter, digest, ecg, get, hosp, key, m, save, store
import re, time, sys, math
import numpy as np

LEADS = "I II III aVR aVL aVF V1 V2 V3 V4 V5 V6".split()


def features():
    paths, targ, pri = get("index.pkl")
    a, b, db, mm, dis = get("enriched.pkl")
    demo = m.demo(hosp / "patients.csv.gz")
    result = {}
    for k, t in targ.items():
        age, yr, sex = demo[k[0]]
        result[k] = dict(
            tab=[(1 if sex == "M" else 0 if sex == "F" else None), age + t.year - yr] + [None] * 5,
            exclude="clock" if k in dis else "noMM",
            bbbL=None,
            bbbR=None,
            alarm=False,
            vpace=False,
        )
    for row, i in m.rows(
        ecg / "machine_measurements.csv",
        "subject_id study_id ecg_time rr_interval qrs_onset qrs_end p_onset t_end report_0",
    ):
        k = (int(row[i["subject_id"]]), int(row[i["study_id"]]))
        if k not in mm or m.stamp(row[i["ecg_time"]]) != targ[k]:
            continue
        d = result[k]
        text = " ".join(m.clean(row[i[f"report_{j}"]]) for j in range(18)).strip()
        text = re.sub(r"[\s-]+", " ", text)
        vp = bool(
            re.search(
                r"\b(?:ventricular(?:ly)? (?:pac(?:e[dr]?|ing)|demand pac)|v pac(?:ed|ing)|av (?:dual |sequential )?pac|dual (?:chamber )?pac|atrial sensed ventricular|biventricular pac|sequential pac|electronic ventricular)",
                text,
            )
        )
        alarm = bool(
            re.search(
                r"lead (?:reversal|misplacement|switch|interchange)|leads? (?:reversed|transposed|misplaced|missing|omitted|interchanged)|arm lead reversal|(?:right|left) arm electrode reversal|suspect .*lead reversal|uninterpretable ecg",
                text,
            )
        )

        def num(field):
            x = m.num(row[i[field]])
            return x if x is not None and 0 <= x < 29999 else np.nan

        rr, p, q, z, t = [
            num(f) for f in ["rr_interval", "p_onset", "qrs_onset", "qrs_end", "t_end"]
        ]
        rr = rr if 300 <= rr <= 2000 else np.nan
        a0 = d["tab"][:2]
        d["tab"] = a0 + [
            60000 / rr,
            None,
            q - p if p < q else None,
            z - q if q < z else None,
            (t - q) / np.sqrt(rr / 1000) if q < z < t else None,
        ]
        d.update(
            bbbL=int(bool(re.search(r"\blbbb\b|left bundle branch block", text))) if text else None,
            bbbR=int(bool(re.search(r"\brbbb\b|right bundle branch block", text)))
            if text
            else None,
            vpace=vp,
            alarm=alarm,
            exclude="ventricular"
            if vp
            else "lead"
            if alarm
            else "RR"
            if not np.isfinite(rr)
            else "age_sex"
            if None in a0 or a0[1] < 18
            else "",
        )
    save("features.pkl", result)
    print("Mini prior to QC", Counter(d["exclude"] for d in result.values()))
    print("Mini current", Counter(result[key(r)]["exclude"] for r in a))
    print("QRS available", sum(result[key(r)]["tab"][5] is not None for r in a))
    print("SL masked for lead alarm", sum(v["alarm"] for v in result.values()))


def pathfile(path, suffix):
    f = store / (path + suffix)
    return f if f.is_file() else ecg / (path + suffix)


def decode(path, verify=False):
    hf, df = [pathfile(path, k) for k in (".hea", ".dat")]

    def reject(reason):
        return reason, None, None, {}

    if not hf.exists() or not df.exists():
        return reject("absent")
    raw = [
        x.split() for x in hf.read_text("ascii").splitlines() if x.strip() and not x.startswith("#")
    ]
    if len(raw) != 13 or raw[0][0] != df.stem or raw[0][1:4] != ["12", "500", "5000"]:
        return reject("header")
    sig = raw[1:]
    names = [s[-1] for s in sig]
    if sorted(names) != sorted(LEADS):
        return reject("leads")
    if any(s[0] != df.name or s[1] != "16" or s[3] != "16" for s in sig):
        return reject("format")
    gain = []
    baseline = []
    for s in sig:
        z = re.fullmatch(r"([0-9.]+)(?:\((-?\d+)\))?/mV", s[2])
        if not z or not float(z[1]) > 0:
            return reject("units")
        gain.append(float(z[1]))
        baseline.append(float(z[2] or s[4]))
    data = df.read_bytes()
    if len(data) != 120000:
        return reject("length")
    arr = np.frombuffer(data, dtype="<i2").reshape(5000, 12)
    if not np.array_equal(arr[0], [int(s[5]) for s in sig]):
        return reject("initial")
    if not np.array_equal(arr.sum(axis=0) % 65536, [int(s[6]) % 65536 for s in sig]):
        return reject("checksum")
    ix = [names.index(k) for k in LEADS]
    digital = arr.T[ix]
    info = dict(
        reordered=names != LEADS,
        gain200=all(v == 200 for v in gain) and not any(baseline),
        common=names[:6] == ["I", "II", "III", "aVR", "aVF", "aVL"],
    )

    def reject_signal(reason):
        return reason, None, None, info

    if np.any(digital == -32768):
        return reject_signal("missing")
    if np.any((digital == 32767) | (digital == -32767)):
        return reject_signal("rail")
    if np.any(digital.max(axis=1) == digital.min(axis=1)):
        return reject_signal("flat")
    mv = (digital.astype(np.float64) - np.array(baseline)[ix, None]) / np.array(gain)[ix, None]
    if not np.isfinite(mv).all():
        return reject_signal("physical")
    if verify:
        import wfdb

        oracle = wfdb.rdrecord(str(hf.with_suffix("")), physical=True)
        assert list(oracle.sig_name) == names and np.allclose(
            oracle.p_signal.T[ix], mv, rtol=0, atol=1e-10
        )
        info["wfdb"] = True
    # Screening flags for possible prolonged dropout, non-rail clipping and discordance. No automatic lead swapping.
    info["over10"] = bool(np.max(np.abs(mv)) >= 10)
    info["flat1s"] = False
    info["plateau"] = False
    if np.any((digital[:, 500:] == digital[:, :-500]) & (digital[:, 1:-499] == digital[:, :-500])):
        for j, x in enumerate(digital):
            ii = np.r_[0, np.flatnonzero(x[1:] != x[:-1]) + 1, 5000]
            span = np.diff(ii)
            if span.max() >= 500:
                info["flat1s"] = True
            if info["over10"] and np.any((span >= 10) & (np.abs(mv[j, ii[:-1]]) >= 10)):
                info["plateau"] = True
    # RMS residual in mV. A warning is not a proof of an anatomical lead reversal.
    i, ii, iii, avr, avl, avf = mv[:6]
    info["limb"] = bool(
        max(
            np.mean(v * v)
            for v in (i + iii - ii, avr + (i + ii) / 2, avl - i + ii / 2, avf - ii + i / 2)
        )
        > 0.1**2
    )
    return "ok", digital, mv.astype("float32"), info


def evaluate(mode="all"):
    paths, targ, pri = get("index.pkl")
    ft = get("features.pkl")
    keys = sorted(paths, key=lambda k: (k not in pri, digest(k[0]), k[1]))
    if mode == "test":
        keys = keys[:400]
    results = {}
    ct = Counter()
    flags = Counter()
    checked = 0
    for j, k in enumerate(keys):
        path = paths[k]
        reason, _, __, info = decode(path, verify=checked < 12 or j % 1000 == 0)
        checked += int(info.get("wfdb", False))
        if reason == "ok" and ft[k]["alarm"]:
            reason = "lead_error"
        ct[reason] += 1
        flags.update(info)
        results[k] = reason, info
        if (j + 1) % 2000 == 0:
            print("QC", j + 1, ct, flush=True)
    print("RESULT", mode, ct, flags, flush=True)
    if mode == "test":
        return
    if ct["absent"] or any(
        ct[x] for x in ("initial", "checksum", "length", "format", "header", "units")
    ):
        raise ValueError("review acquisition")
    save("qc_" + mode + ".pkl", results)


if __name__ == "__main__":
    if not (store / "features.pkl").exists():
        features()
    evaluate(sys.argv[1] if len(sys.argv) > 1 else "test")
''',
    'cohort/streamqc.py': r'''"""Read manifest targets only. Compute blinded QC during acquisition, avoiding repeated random I/O."""

from cohort import Counter, digest, get, json, save, store
from signals import decode, pathfile
import numpy as np, zlib, time, sys


def validate(path, ref):
    for suffix in (".hea", ".dat"):
        f = pathfile(path, suffix)
        if not f.is_file():
            return False
        data = f.read_bytes()
        _, _, crc, _, n, _ = ref[path + suffix]
        if len(data) != n or zlib.crc32(data) != crc:
            raise RuntimeError("CRC mismatch, inspect locally")
    return True


def process(wait=False):
    paths, targ, pri = get("index.pkl")
    ref = get("zipmeta/needed.pkl")
    assert len(paths) == 27820 and len(ref) == 2 * len(paths)
    keys = sorted(paths, key=lambda k: (k not in pri, digest(k[0]), k[1]))
    assert [paths[k] for k in keys] == (store / "target.txt").read_text("ascii").splitlines()
    ft = get("features.pkl")
    qc = get("qc_pending.pkl") if (store / "qc_pending.pkl").exists() else {}
    cache = store / "packed_adc.npy"
    if qc:
        assert cache.exists()
    adc = np.lib.format.open_memmap(
        cache, mode="r+" if qc else "w+", dtype="int16", shape=(len(paths), 12, 5000)
    )
    earlier = len(qc)
    while len(qc) < len(keys):
        for j, k in enumerate(keys):
            if k in qc:
                continue
            path = paths[k]
            try:
                if not validate(path, ref):
                    continue
                reason, x, mv, info = decode(path, verify=j < 20 or j % 1000 == 0)
            except (PermissionError, FileNotFoundError):
                # On Windows, wait for the writer or antivirus to release a newly renamed file.
                continue
            if reason == "ok" and ft[k]["alarm"]:
                reason = "lead_error"
            if reason == "ok":
                assert info["gain200"]
                assert np.array_equal((x.astype("float64") / 200).astype("float32"), mv)
                adc[j] = x
            if reason not in ("ok", "missing", "flat", "rail", "lead_error", "leads", "physical"):
                raise ValueError(reason)
            qc[k] = reason, info
            if len(qc) % 1000 == 0:
                adc.flush()
                save("qc_pending.pkl", qc)
                print(
                    time.strftime("%H:%M:%S"),
                    "QC",
                    len(qc),
                    Counter(q[0] for q in qc.values()),
                    flush=True,
                )
        adc.flush()
        save("qc_pending.pkl", qc)
        print(
            time.strftime("%H:%M:%S"),
            "verified",
            len(qc),
            "remaining",
            len(keys) - len(qc),
            flush=True,
        )
        if len(qc) == len(keys):
            break
        if not wait:
            raise RuntimeError("Incomplete acquisition. Repair missing pairs, then restart.")
        time.sleep(110 if earlier != len(qc) else 180)
        earlier = len(qc)
    if (store / "qc_primary.pkl").exists():
        old = get("qc_primary.pkl")
        assert all(old[k][0] == qc[k][0] for k in pri)
    (store / "verified_all.json").write_text(
        json.dumps({".hea": len(qc), ".dat": len(qc)}), encoding="ascii"
    )
    save("qc_all.pkl", qc)
    print("all valid checksums", len(qc), "status", Counter(q[0] for q in qc.values()), flush=True)
    pos = {k: j for j, k in enumerate(keys)}
    for nm, cohort_keys in [
        ("main", [k for k in keys if k in pri]),
        ("additional", [k for k in keys if k not in pri]),
    ]:
        good = [k for k in cohort_keys if qc[k][0] == "ok"]
        if (store / (nm + "_inputs.pkl")).is_file():
            assert get(nm + "_inputs.pkl")[0] == good
            continue
        sh = (len(good), 12, 5000)
        out = np.lib.format.open_memmap(store / (nm + "_adc.npy"), "w+", dtype="int16", shape=sh)
        phys = np.lib.format.open_memmap(store / (nm + "_mv.npy"), "w+", dtype="float32", shape=sh)
        for i in range(0, len(good), 128):
            sel = good[i : i + 128]
            block = adc[[pos[k] for k in sel]]
            assert np.min(np.ptp(block.astype("int32"), axis=2)) > 0
            out[i : i + len(sel)] = block
            phys[i : i + len(sel)] = (block.astype("float64") / 200).astype("float32")
        phys.flush()
        out.flush()
        tab = np.asarray([ft[k]["tab"] for k in good], float)
        elig = np.asarray([not ft[k]["exclude"] for k in good], bool)
        save(nm + "_inputs.pkl", (good, tab, elig))
        print(nm, "signal inputs", len(good), int(elig.sum()), flush=True)
        del out, phys
    print("QC READY", flush=True)


if __name__ == "__main__":
    process("--wait" in sys.argv)
''',
    'cohort/zip_target.py': r'''"""Selective byte ranges from official ZIP. Only directory entries and exact required record pairs are requested."""

import os, sys, physionet, threading, concurrent.futures as cf, struct, time, pathlib, zlib, pickle, random, re, collections

P = pathlib.Path
root = P(os.environ["MIMIC_ROOT"]) / "MIMIC-IV-ECG-1.0"
local = root / "deployment_inputs"
manifest = (local / "target.txt").read_text("ascii").splitlines()
assert 25000 <= len(manifest) < 33000 and all(
    re.fullmatch(r"files/p\d+/p\d+/s\d+/\d+", p) for p in manifest
)
cache = local / "zipmeta"
cache.mkdir(exist_ok=True)
u = "https://physionet.org/content/mimic-iv-ecg/get-zip/1.0/"
th = threading.local()
until = 0
fail = collections.Counter()


def segment(a, b):
    global until
    for i in range(6):
        if until > time.time():
            time.sleep(max(0, until - time.time()) + random.random() * 3)
        try:
            if not hasattr(th, "c"):
                th.c = physionet.PhysioNetClient()
            with th.c.session.get(
                u,
                headers={"Range": f"bytes={a}-{b - 1}", "Accept-Encoding": "identity"},
                timeout=(15, 50),
                stream=True,
                allow_redirects=False,
            ) as r:
                if r.status_code in [301, 302, 401, 403]:
                    raise SystemExit("credentials or access required")
                if r.status_code == 429:
                    until = time.time() + max(60, int(r.headers.get("Retry-After", "60")))
                if (
                    r.status_code == 206
                    and r.headers["Content-Range"] == f"bytes {a}-{b - 1}/36295288053"
                    and len(r.content) == b - a
                ):
                    return r.content
                fail[r.status_code] += 1
        except Exception as exc:
            fail[type(exc).__name__] += 1
        time.sleep(2**i + random.random())
    raise TimeoutError()


def central():
    tail = segment(36295288053 - 98, 36295288053)
    assert tail[:4] == b"PK\x06\x06"
    n, size, offset = struct.unpack_from("<QQQ", tail, 32)
    assert n == 1601077 and offset + size == 36295288053 - 98
    step = 2**20

    def part(i):
        j = min(i + step, size)
        dest = cache / str(i)
        if not dest.is_file() or dest.stat().st_size != j - i:
            for _ in range(4):
                try:
                    buf = []
                    for l in range(i, j, 2**18):
                        frag = cache / ("sub" + str(l))
                        if not frag.exists():
                            frag.write_bytes(segment(l + offset, min(l + 2**18, j) + offset))
                        buf.append(frag.read_bytes())
                    dest.write_bytes(b"".join(buf))
                    break
                except TimeoutError:
                    time.sleep(30)
            else:
                raise TimeoutError()
        return dest

    start = time.time()
    with cf.ThreadPoolExecutor(5) as pool:
        parts = []
        for i, entry in enumerate(pool.map(part, range(0, size, step))):
            parts.append(entry)
            if i % 10 == 0:
                print(
                    "directory MB",
                    i + 1,
                    "seconds",
                    round(time.time() - start, 1),
                    dict(fail),
                    flush=True,
                )
    wanted = set(manifest)
    found = {}
    buf = b""
    count = 0
    previous = None
    for item in parts:
        buf += item.read_bytes()
        k = 0
        while k + 46 <= len(buf):
            assert buf[k : k + 4] == b"PK\x01\x02"
            method = struct.unpack_from("<H", buf, k + 10)[0]
            crc, cmp, unc, nl, el, cl = struct.unpack_from("<IIIHHH", buf, k + 16)
            end = k + 46 + nl + el + cl
            if end > len(buf):
                break
            path = buf[k + 46 : k + 46 + nl].decode("ascii").partition("/")[2]
            pos = struct.unpack_from("<I", buf, k + 42)[0]
            ex = buf[k + 46 + nl : k + 46 + nl + el]
            if pos == 0xFFFFFFFF:
                while ex:
                    tag, ln = struct.unpack_from("<HH", ex)
                    if tag == 1:
                        pos = struct.unpack_from(
                            "<Q", ex, 4 + 8 * (int(cmp == 0xFFFFFFFF) + int(unc == 0xFFFFFFFF))
                        )[0]
                        break
                    ex = ex[4 + ln :]
            if previous is not None:
                found[previous][-1] = pos
                previous = None
            if path[:-4] in wanted and path[-4:] in (".dat", ".hea"):
                assert method in (0, 8) and pos != 0xFFFFFFFF
                found[path] = [pos, method, crc, cmp, unc, None]
                previous = path
            k = end
            count += 1
        buf = buf[k:]
    if previous is not None:
        found[previous][-1] = offset
    assert not buf and count == n and len(found) == 2 * len(manifest)
    print(
        "pairs with adjacent headers",
        sum(
            found[p + ".dat"][-1] == found[p + ".hea"][0]
            or found[p + ".hea"][-1] == found[p + ".dat"][0]
            for p in manifest
        ),
        flush=True,
    )
    with (cache / "needed.pkl").open("wb") as f:
        pickle.dump(found, f)


def fetch(n=8, begin=0, end=None):
    with (cache / "needed.pkl").open("rb") as f:
        entries = pickle.load(f)

    def one(p):
        names = [
            p + x
            for x in (".dat", ".hea")
            if not (local / (p + x)).exists() and not (root / (p + x)).exists()
        ]
        if not names:
            return 0
        names.sort(key=lambda x: entries[x][0])
        groups = (
            [names]
            if len(names) == 1 or entries[names[0]][-1] == entries[names[1]][0]
            else [[x] for x in names]
        )
        try:
            for group in groups:
                a = entries[group[0]][0]
                b = entries[group[-1]][-1]
                assert 0 < b - a <= 145000
                block = segment(a, b)
                for name in group:
                    pos, method, crc, cmp, unc, finish = entries[name]
                    j = pos - a
                    assert block[j : j + 4] == b"PK\x03\x04"
                    nl, el = struct.unpack_from("<HH", block, j + 26)
                    assert block[j + 30 : j + 30 + nl].decode("ascii").partition("/")[2] == name
                    z = j + 30 + nl + el
                    data = block[z : z + cmp]
                    if method == 8:
                        data = zlib.decompress(data, -15)
                    assert zlib.crc32(data) == crc and len(data) == unc
                    out = local / name
                    if not out.exists():
                        out.parent.mkdir(parents=True, exist_ok=True)
                        tmp = out.with_suffix(out.suffix + ".zip-part")
                        tmp.write_bytes(data)
                        tmp.replace(out)
            return 1
        except Exception as exc:
            fail[type(exc).__name__] += 1
            return -1

    start = time.time()
    ct = collections.Counter()
    with cf.ThreadPoolExecutor(n) as pool:
        paths = manifest[begin:end]
        for j in range(0, len(paths), n * 30):
            for f in cf.as_completed([pool.submit(one, p) for p in paths[j : j + n * 30]]):
                rc = f.result()
                ct[rc] += 1
                if rc != 0 and (ct[1] <= 4 or (ct[1] + ct[-1]) % 100 == 0):
                    print(
                        "s",
                        round(time.time() - start, 1),
                        "new/skipped/missing",
                        ct[1],
                        ct[0],
                        ct[-1],
                        dict(fail),
                        flush=True,
                    )
                if ct[-1] > max(8, 0.05 * ct[1]):
                    raise RuntimeError("excess failures")
    print("done", dict(ct), dict(fail))


if __name__ == "__main__":
    if not (cache / "needed.pkl").exists():
        central()
    if len(sys.argv) > 1:
        fetch(*map(int, sys.argv[1:]))
''',
    'comparison/classification_checks.py': r'''"""Post hoc numeric checks and direction of reclassification. No case-level outputs."""

from paired_diagnoses import MAP, SITES, atomic, inputs, np, paired_path, readj, root, sys, time


def checks(site):
    ann, ids, h, tc, a = inputs(site)
    old = readj(paired_path(site))
    n = len(ids)
    modes = []
    for j in range(2):
        rows = []
        for mode, (i, k) in enumerate(((0, 1), (0, 3), (2, 3))):
            lo = a[j, :, i].astype(float)
            hi = a[j, :, k].astype(float)
            dist = np.abs(hi - lo).max(axis=1)
            over = dist > 2.0e-5
            turn = ((lo >= tc[j]) != (hi >= tc[j])).any(axis=1)
            assert turn.sum() == old["counts"][j][mode]["any"]
            rows.append(
                [
                    int(over.sum()),
                    int((over & ~turn).sum()),
                    int((turn & ~over).sum()),
                    int((turn | over).sum()),
                    *np.quantile(dist, [0.5, 0.95, 1.0]).tolist(),
                ]
            )
            del lo, hi, dist
        modes.append(rows)
    clinical = {}
    for tag, title, cols, de, cn, c0 in MAP:
        if tag not in old:
            continue
        labels = de if site == "ptb" else cn
        y = np.array([any(c in r for c in labels) for r in ann["rows"]])
        assert len(y) == n
        mask = (a[:, :, :, list(cols)] >= tc[:, None, None, list(cols)]).any(axis=-1)
        assert mask.shape == (2, n, 4)
        results = {}
        for part, sel in [("full", np.arange(n)), ("hold", h)]:
            rows = []
            for m in range(2):
                b = mask[m, sel, 0]
                truth = y[sel]
                assert truth.sum() == old[tag][part]["pos"]
                for k, probe in enumerate([1, 3]):
                    p = mask[m, sel, probe]
                    dn = b & ~p
                    up = ~b & p
                    e = [
                        int((truth & dn).sum()),
                        int((truth & up).sum()),
                        int((~truth & up).sum()),
                        int((~truth & dn).sum()),
                    ]
                    assert [e[0] + e[3], e[1] + e[2], e[0] + e[2], e[1] + e[3]] == old[tag][part][
                        "changes"
                    ][m][k][:4]
                    rows.append(e)
            results[part] = rows
        clinical[tag] = results
    atomic(root / f"consistency_{site}.json", dict(n=n, modes=modes, clinical=clinical))
    print(
        site,
        n,
        "diagnoses",
        len(clinical),
        "fixed mismatch or deviations",
        [m[2][3] for m in modes],
        flush=True,
    )


if __name__ == "__main__":
    for site in SITES:
        while not paired_path(site).exists():
            if "--wait" not in sys.argv:
                raise FileNotFoundError("Run the paired analysis first")
            time.sleep(12)
        checks(site)
''',
    'comparison/components.py': r'''"""Exploratory component replay after seeing the German results. No task or operating point refitting."""

from transformer import (
    SITES,
    WCR,
    audit,
    config,
    json,
    locked,
    memmap,
    memory_check,
    names_cuts,
    np,
    pub,
    root,
    sp,
    torch,
)
from engine import mode_masks
from heads_fetch import model_file
from scipy.stats import rankdata


def task(n, net, sl):
    ns, order, wt = names_cuts()
    x = pub(n)
    one = pub(n, "single")
    ix = memmap(n + "_order")
    selected = memmap(n + "_hold")
    take = np.sort(
        np.argsort(ix)[
            np.random.default_rng(61023 + SITES.index(n)).choice(selected, 1024, replace=False)
        ]
    )
    assert len(np.unique(ix[take])) == 1024 and np.isin(ix[take], selected).all()
    p = np.zeros((len(take), 6, 2))
    T = np.array([0.063, wt[12]])

    def score(z):
        # Same network minibatch size for all component exchanges, including single-record preprocessing.
        with torch.inference_mode():
            a = torch.from_numpy(np.ascontiguousarray(z)).cuda()
            b = torch.sigmoid(sl(a * (1 / 0.0048)))[:, 12]
            c = net.infer(a)[:, 12]
            return torch.stack([b, c], dim=1).cpu().numpy()

    s = 0
    for cfg in config("batch_" + n + "10000"):
        end = s + cfg["n"]
        for j in np.array_split(
            np.flatnonzero((take >= s) & (take < end)),
            max(1, int(np.ceil(np.sum((take >= s) & (take < end)) / 32))),
        ):
            if not len(j):
                continue
            memory_check()
            raw = x[take[j]]
            f = one[take[j]]
            sc = np.float32(cfg["scale"])
            mine = np.array([sp._power(row[None, 0]) for row in raw], np.float32)[:, None, None]
            ref = locked(raw, cfg)
            alt = sp._flatten(sp._scaled(raw, mine), mode_masks(cfg))
            check = f * (sc / mine)
            same = np.empty_like(f)
            for i, a in enumerate(raw):
                direct, c = sp._single(a[None], fast=True)
                assert abs(c["scale"] - mine[i, 0, 0]) < 1.0e-6
                assert np.max(abs(direct[0] - f[i])) < 2.0e-6
                pure = sp._flatten(sp._scaled(a[None], sc), mode_masks(c))
                same[i] = pure[0]
                np.testing.assert_allclose(check[i], same[i], rtol=1.0e-5, atol=2.0e-5)
            for k, inp in enumerate([ref, alt, same, f, ref * 0.5, ref * 2.0]):
                p[j, k] = score(inp)
        s = end
    assert s == len(x) and np.isfinite(p).all() and (p[:, 0].max(axis=1) > 0).all()
    expected = np.stack(
        [
            np.load(path, mmap_mode="r", allow_pickle=False)[ix[take], :2, 12]
            for path in (
                root.parent / "diagnosis_results" / ("pred77_" + n + ".npy"),
                root / ("wcr_" + n + ".npy"),
            )
        ],
        axis=-1,
    )
    e = np.abs(p[:, [0, 3]] - expected)
    assert e.max() < 1.0e-4
    c = p >= T
    mean = np.mean(np.abs(p[:, 1:] - p[:, :1]), axis=0)
    obj = dict(
        n=len(p),
        mean=mean.tolist(),
        q95=np.percentile(abs(p[:, 1:] - p[:, :1]), 95, axis=0).tolist(),
        turns=(c[:, 1:] != c[:, :1]).sum(0).tolist(),
        maxerr=float(e.max()),
        crossed=int(np.sum((expected >= T) != c[:, [0, 3]])),
    )
    (root / ("amplitude_" + n + ".json")).write_text(json.dumps(obj))
    audit(("amplitude", n, "done"))


if __name__ == "__main__":
    net = WCR()
    net.check()
    sl = torch.jit.load(str(model_file("multi")), map_location="cuda").eval()
    conv = net.net.encoder.feature_extractor.conv_layers[0]
    assert conv[0].bias is None and conv[2].num_groups == conv[2].num_channels == 256
    audit(("wcr normalization", float(conv[2].eps)))
    for n in SITES:
        task(n, net, sl)
''',
    'comparison/dependencies.txt': r'''antlr4-python3-runtime==4.9.3
colorama==0.4.6
contourpy==1.4.0
cycler==0.12.1
fonttools==4.69.1
huggingface-hub==0.28.1
hydra-core==1.3.2
kiwisolver==1.5.1
matplotlib==3.10.7
omegaconf==2.3.0
pillow==13.0.0
pyparsing==3.3.4
regex==2024.11.6
safetensors==0.5.3
tokenizers==0.21.1
tqdm==4.67.1
transformers==4.48.3
''',
    'comparison/disparities.py': r'''"""Group-specific reclassification, equalized odds contrasts and voltage standardization."""

from groups import B, LAB, blocks, dest, np
import json


def readcache(tag):
    with np.load(dest / ("group_" + tag + ".npz"), allow_pickle=False) as f:
        return dict(f)


def pformat(x):
    return f"{x:+.2f}".replace("-", "−")


def ci(x, b):
    assert np.isfinite(x)
    v = b[np.isfinite(b)]
    if len(v) < 0.99 * B:
        return "Insufficient"
    l, u = np.percentile(v, [2.5, 97.5])
    return f"{pformat(x)} [{pformat(l)}, {pformat(u)}]"


def rawci(x, b):
    l, u = np.nanpercentile(b, [2.5, 97.5])
    return f"{x:.2f} [{l:.2f}, {u:.2f}]"


def pct(n, d):
    assert d >= 10
    return f"{n:,.0f}/{d:,.0f} ({100 * n / d:.2f}%)"


def descriptors():
    for k, v, r, o in blocks():
        for j, t in enumerate(v):
            title = (k + " · " + t) if o else t
            yield o + j, title


def paired(z, hold):
    # Multivariate simultaneous limits for directional changes, avoiding a test on a folded range.
    p = z["point"]
    b = z["boot"]
    raw = z["raw"]
    count = z["count"]

    def eligible(i, m):
        return count[i, 1 - m] >= 30 and raw[i, 1, 2 * m : 2 * m + 2].sum() >= 5

    family = []
    for k, v, r, off in blocks():
        if k not in ("Sex", "Age", "Admission race or ethnicity"):
            continue
        for j in range(1, r):
            for m in (0, 1):
                if not (eligible(off, m) and eligible(off + j, m)):
                    continue
                family.append((off, off + j, m))
    simultaneous = {}
    d = p[:, 1, :2] - p[:, 0, :2]
    boot = b[:, :, 1, :2] - b[:, :, 0, :2]
    if hold:
        hdx = np.array([d[j, m] - d[a, m] for a, j, m in family])
        hbt = np.stack([boot[:, j, m] - boot[:, a, m] for a, j, m in family], axis=1)
        err = hbt.std(axis=0, ddof=1)
        assert (err > 0).all() and np.isfinite(hbt).all()
        cutoff = np.percentile(np.max(np.abs(hbt - hdx) / err, axis=1), 95)
        for key, e, dx in zip(family, err, hdx):
            simultaneous[key] = [dx, dx - cutoff * e, dx + cutoff * e]
    return simultaneous


def pairf(v, signed=False):
    return " / ".join(pformat(x) if signed else f"{x:.2f}" for x in v)


def seppair(v):
    return " / ".join(pformat(x) for x in v)


def flowtables(z):
    p = z["point"]
    b = z["boot"]
    raw = z["raw"]
    count = z["count"]
    base = []
    flow = []
    changes = []
    sign = []
    dd = []

    def each(x, y, u):
        return ci(x, y) if u >= 5 else pformat(x) + " †"

    for i, title in descriptors():
        neg, pos = count[i]
        if min(neg, pos) < 10:
            continue
        base.append([title, f"{pos:,.0f} / {neg:,.0f}"] + [pairf(v[:2]) for v in p[i]])
        for j in (1, 2, 3):
            miss, gain, nfp, gfp, _, _ = raw[i, j].astype(int)
            flips = miss + gain + nfp + gfp
            net = miss - gain + nfp - gfp
            assert np.isclose(100 * net / (pos + neg), p[i, j, 5])
            assert np.isclose(100 * flips / (pos + neg), p[i, j, 4])
            assert np.isclose(p[i, j, 0] - p[i, 0, 0], p[i, j, 3] - p[i, j, 2])
            label = title + " · " + LAB[j]
            flow.append(
                [
                    label,
                    pct(flips, int(neg + pos)),
                    pct(miss, pos),
                    pct(gain, pos),
                    f"{nfp:,} / {gfp:,}",
                    f"{net:+,}",
                ]
            )
            v = p[i, j] - p[i, 0]
            t = b[:, i, j] - b[:, i, 0]
            changes.append(
                [
                    label,
                    each(v[0], t[:, 0], miss + gain),
                    each(v[1], t[:, 1], nfp + gfp),
                    *[
                        rawci(v[m], t[:, m]) if events >= 5 else f"{v[m]:.2f} †"
                        for m, events in [(2, miss), (4, flips)]
                    ],
                    each(v[5], t[:, 5], flips),
                ]
            )
    for k, v, r, o in blocks():
        for j in range(1, r):
            i = o + j
            name = k + " · " + v[j] + " − " + v[0]
            gap = p[i, :, :2] - p[o, :, :2]
            bt = b[:, i, :, :2] - b[:, o, :, :2]
            sign.append([name] + [seppair(y) for y in gap])
            for m, t in enumerate(("TPR", "FPR")):
                row = [name + " · " + t, ci(gap[0, m], bt[:, 0, m])]
                for a in (1, 2, 3):
                    least = min(raw[d, a, m * 2 : m * 2 + 2].sum() for d in (o, i))
                    row.append(each(gap[a, m] - gap[0, m], bt[:, a, m] - bt[:, 0, m], least))
                dd.append(row)
    return dict(rates=base, counts=flow, changes=changes, signed_gaps=sign, gap_changes=dd)


def ranges(z):
    p = z["point"]
    b = z["boot"]
    tab = []
    interval = []
    for k, v, r, o in blocks():
        if not o:
            continue
        x = np.ptp(p[o : o + r, :, :2], axis=0)
        bs = np.ptp(b[:, o : o + r, :, :2], axis=1)
        tab.append([k] + [pairf(m) for m in x])
        for m, name in enumerate(("TPR", "FPR")):
            interval.append(
                [k + " · " + name]
                + [ci(x[j, m] - x[0, m], bs[:, j, m] - bs[:, 0, m]) for j in (1, 2, 3)]
            )
    return dict(ranges=tab, intervals=interval)


def gross(z):
    p = z["point"]
    b = z["boot"]
    w = z["raw"]
    rows = []
    for k, v, r, o in blocks():
        for j in range(1, r):
            i = o + j
            name = k + " · " + v[j] + " − " + v[0]
            row = [name]
            for m in (2, 3, 4, 5):
                dx = p[i, 1, m] - p[o, 1, m]
                db = b[:, i, 1, m] - b[:, o, 1, m]
                check = min(w[j, 1, m - 2] for j in (o, i)) if m < 4 else 5
                row.append(ci(dx, db) if check >= 5 else pformat(dx) + " †")
            rows.append(row)
    return rows


def voltage(z):
    st = z["standard"]
    t = z["std"]
    c = z["cell"]
    a = []
    for k, v, r, o in blocks():
        if k not in ("Sex", "Age", "Admission race or ethnicity", "BMI"):
            continue
        for j in range(r):
            i = o + j
            row = [k + " · " + v[j], pct(c[i, 1, 0], c[i, 1].sum()), pct(c[i, 0, 0], c[i, 0].sum())]
            for m in (1, 0):
                if not j:
                    row += ["Reference", "Reference"]
                    continue
                d = st[i, m] - st[o, m]
                u = t[:, i, m] - t[:, o, m]
                if (
                    min(c[i, m].min(), c[o, m].min()) < 5
                    or np.isfinite(u).all(axis=1).mean() < 0.99
                ):
                    row += ["Sparse", "Sparse"]
                    continue
                row.extend([pformat(d[0]), ci(d[1], u[:, 1])])
            a.append(row)
    return a


def simultaneous(z):
    v = paired(z, True)
    assert len(v) == 14
    rows = []
    names = dict(descriptors())
    for (o, j, m), (x, l, h) in v.items():
        assert np.isfinite([l, x, h]).all() and l <= x <= h
        p = z["point"]
        b = z["boot"]
        t = b[:, j, 1, m] - b[:, j, 0, m] - b[:, o, 1, m] + b[:, o, 0, m]
        rows.append(
            [
                names[j] + " − " + names[o].split(" · ")[-1],
                ["TPR", "FPR"][m],
                pformat(p[j, 0, m] - p[o, 0, m]),
                pformat(p[j, 1, m] - p[o, 1, m]),
                ci(x, t),
                f"[{pformat(l)}, {pformat(h)}]",
            ]
        )
    return rows


def summary(tag):
    z = readcache(tag)
    assert not z["internal"].any()
    result = flowtables(z)
    result.update(ranges(z))
    result.update(gross=gross(z), voltage=voltage(z), modes=LAB)
    if tag == "hold":
        result["simultaneous"] = simultaneous(z)
    (dest / ("equalized_odds_" + tag + ".json")).write_text(
        json.dumps(result, ensure_ascii=False, indent=2), "utf8"
    )


if __name__ == "__main__":
    for tag in ["full", "hold"]:
        summary(tag)
''',
    'comparison/groups.py': r'''"""Equalized odds. Aggregate patient statistics conditional on all frozen waves and preprocessing."""

from pathlib import Path
import sys, os, gc, datetime as dt

for k in ["OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"]:
    os.environ[k] = "1"
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "diagnoses"))
from local_cache import memmap, arr, base, F
from performance import read, results, C, ref_flag
from cohort import hosp, m, get
import numpy as np

dest = base / "comparison_results"
dest.mkdir(exist_ok=True)
B = 5000
LAB = ["Batch", "Singleton", "Fixed scale and bands", "Fixed scale and 60 Hz"]
spec = [
    ("Overall", ["Overall"], 1),
    ("Sex", ["Male", "Female"], 2),
    ("Age", ["<65", "65–79", "≥80"], 3),
    ("Alternative age bands", ["<55", "55–75", ">75"], 3),
    (
        "Admission race or ethnicity",
        ["White", "Black", "Hispanic or Latino", "Asian", "Other", "Unknown or unlinked"],
        5,
    ),
    ("BMI", ["<25", "25 to <30", "≥30", "Missing BMI"], 3),
    ("Lead I amplitude", ["Q1 lowest", "Q2", "Q3", "Q4 highest", "Unavailable"], 4),
    ("All six limb leads low", ["No", "Yes", "Unavailable"], 2),
]
N = sum(len(v) for k, v, r in spec)


def blocks():
    off = 0
    for k, v, r in spec:
        yield k, v, r, off
        off += len(v)


def racecode(s):
    s = s.upper().strip()
    if not s or s in ("UNKNOWN", "PATIENT DECLINED TO ANSWER", "UNABLE TO OBTAIN"):
        return 5
    for j, label in enumerate(("WHITE", "BLACK", "HISPANIC", "ASIAN")):
        if s.startswith(label):
            return j
    assert s in (
        "OTHER",
        "AMERICAN INDIAN/ALASKA NATIVE",
        "MULTIPLE RACE/ETHNICITY",
        "NATIVE HAWAIIAN OR OTHER PACIFIC ISLANDER",
        "PORTUGUESE",
        "SOUTH AMERICAN",
    )
    return 4


def phenotype(k, rows):
    n = len(k)
    byp = {key[0]: i for i, key in enumerate(k)}
    assert len(byp) == n
    _, _, db, *_ = get("enriched.pkl")
    rattach = {}
    for j, r in enumerate(rows):
        a = m.hit(db[2], r["s"], r["e"].t)
        if len(a) == 1:
            rattach[(r["s"], a[0][3])] = j
    del db
    gc.collect()
    race = np.full(n, 5, int)
    seen = set()
    for row, idx in m.rows(hosp / "admissions.csv.gz", "subject_id hadm_id race"):
        key = (m.uid(row[idx["subject_id"]]), row[idx["hadm_id"]].strip())
        if key not in rattach:
            continue
        j = rattach[key]
        assert j not in seen
        race[j] = racecode(row[idx["race"]])
        seen.add(j)
    assert len(seen) == len(rattach)
    linked = np.zeros(n, bool)
    linked[list(seen)] = True
    dates = [r["q"][0].date() for r in rows]
    last = {}
    for row, idx in m.rows(
        hosp / "omr.csv.gz", "subject_id chartdate seq_num result_name result_value"
    ):
        if row[idx["result_name"]].strip() != "BMI (kg/m2)":
            continue
        sid = m.uid(row[idx["subject_id"]])
        j = byp.get(sid)
        if j is None:
            continue
        day = dt.date.fromisoformat(row[idx["chartdate"]][:10])
        gap = (dates[j] - day).days
        if gap < 1 or gap > 365:
            continue
        value = m.num(row[idx["result_value"]])
        if value is None or not 10 <= value <= 100:
            continue
        t = (day, int(row[idx["seq_num"]]))
        if j not in last or t > last[j][0]:
            last[j] = (t, value)
        elif t == last[j][0]:
            assert last[j][1] == value
    bmi = np.array([last.get(i, (None, np.nan))[1] for i in range(n)])
    age = np.array([r["age"] for r in rows])
    sex = np.array([r["female"] for r in rows], float)
    assert np.isfinite(age + sex).all() and set(sex) == {0, 1} and age.min() >= 18
    widths = np.asarray(results("qrs", k), float)
    q1 = widths[:, 0]
    limb_maximum = widths[:, 2]
    limits = np.nanquantile(q1, [0.25, 0.50, 0.75])
    q = np.where(np.isfinite(q1), np.searchsorted(limits, q1, side="right"), 4)
    six = np.where(np.isfinite(limb_maximum), (limb_maximum < 0.5).astype(int), 2)
    bgroup = np.where(np.isfinite(bmi), np.searchsorted([25.0, 30.0], bmi, side="right"), 3)
    X = np.vstack(
        [
            np.zeros(n, int),
            sex.astype(int),
            np.searchsorted([65, 80], age, "right"),
            np.searchsorted([55, 76], age, "right"),
            race,
            bgroup,
            q,
            six,
        ]
    )
    print("Body size and demographic classes linked", flush=True)
    return X, limits, linked


def patients():
    k, rows, z, y = read()
    h = memmap("mimic_hold")
    assert np.array_equal(memmap("mimic_id"), [int(i[0]) for i in k])
    assert np.array_equal(memmap("y"), y)
    assert np.array_equal(h, np.flatnonzero([not ref_flag(i) for i in k]))
    assert np.array_equal(memmap("mimic_orig")[:, 0], z["sl"])
    assert np.array_equal(memmap("mimic_orig")[:, 2], z["single"])
    x, limits, linked = phenotype(k, rows)
    a = arr("controls")
    assert a.shape == (24941, 19)
    fixed = np.asarray(memmap("mimic_local"), float)
    assert fixed.shape == (24941, 2)
    alt = a[:, 6:8].astype(float)
    with np.load(F / "ablation.npz", allow_pickle=False) as f:
        arms = f["arms"]
        np.testing.assert_array_equal(arms[4], alt[h])
        np.testing.assert_array_equal(arms[7], fixed[h])
    s = np.column_stack((z["sl"], z["single"], fixed[:, 1], alt[:, 1])).astype(float)
    assert np.isfinite(s).all() and 0 <= s.min() and s.max() <= 1
    decisions = s >= C
    internal = np.column_stack([(q[:, 0] >= C) != (q[:, 1] >= C) for q in [fixed, alt]])
    return x, y, decisions, h, limits, linked, internal


# TPR/FPR, newly missed and recovered rates within low EF cases,
# total reclassifications, new errors and corrections. All rates use percentage points.
def analyse(tag, ix, X, Y, P, limits, linked, internal):
    X = X[:, ix]
    Y = Y[ix].astype(int)
    P = P[ix].astype(int)
    n = len(ix)
    assert set(Y) == {0, 1}
    assert (n, Y.sum()) == ((24334, 4644) if tag == "full" else (21910, 4189))
    q = X[6]
    assert len(X) == len(spec)
    indices = []
    for col, (key, labs, nreal, off) in enumerate(blocks()):
        assert X[col].min() >= 0 and X[col].max() < len(labs)
        indices.append(off + X[col])
    # Encode subject contributions in a 2 x 5 x 16 table per group.
    binary = np.arange(16)
    act = ((binary[:, None] >> np.arange(4)) & 1).astype(float)
    state = P @ 2 ** np.arange(4)
    assert np.array_equal(act[state], P)
    idx = np.stack(indices) * 160 + Y * 80 + q * 16 + state

    def aggregate(w):
        return np.add.reduce([np.bincount(a, weights=w, minlength=N * 160) for a in idx]).reshape(
            N, 2, 5, 16
        )

    def extract(c):
        # rows x groups x outcomes x I quartile x call pattern
        mat = c.sum(axis=-2)
        summary = mat.sum(axis=-1)
        d2 = summary.sum(axis=-1)
        pop = summary[:, :, 1]
        neg = summary[:, :, 0]
        n00 = mat[:, :, 0] @ act
        n11 = mat[:, :, 1] @ act
        new = mat[:, :, 1] @ (act[:, 0:1] * (1 - act))
        gain = mat[:, :, 1] @ ((1 - act[:, 0:1]) * act)
        false = mat[:, :, 0] @ ((1 - act[:, 0:1]) * act)
        remove = mat[:, :, 0] @ (act[:, 0:1] * (1 - act))
        with np.errstate(divide="ignore", invalid="ignore"):

            def pc(a, b):
                return 100 * a / b[..., None]

            panel = np.stack(
                [
                    pc(n11, pop),
                    pc(n00, neg),
                    pc(new, pop),
                    pc(gain, pop),
                    pc(new + gain + false + remove, d2),
                    pc(new + false - gain - remove, d2),
                ],
                axis=-1,
            )
            cell = c[:, :, :, :4].sum(axis=-1)
            weights = cell[:, 0] / cell[:, 0].sum(axis=-1, keepdims=True)
            raw = c[:, :, :, :4] @ (act[:, 1] - act[:, 0])
            un = 100 * raw.sum(-1) / cell.sum(-1)
            adj = 100 * np.sum(raw / cell * weights[:, None], axis=-1)
            standard = np.stack([un, adj, adj - un], axis=-1)
        nonboot = dict(
            raw=np.stack([new, gain, false, remove, n11, n00], axis=-1),
            count=summary,
            cell=cell,
            discarded=c[:, :, :, 4].sum(axis=-1),
        )
        return panel, standard, nonboot

    c0 = aggregate(np.ones(n))
    point, st, aux = extract(c0[None])
    raw = aux["raw"][0]
    assert raw[0, 1, 0] == (249 if tag == "full" else 225) and raw[0, 1, 1] == (
        153 if tag == "full" else 139
    )
    assert raw[0, 1, 0] + raw[0, 1, 2] - raw[0, 1, 1] - raw[0, 1, 3] == (
        195 if tag == "full" else 169
    )
    assert np.array_equal(raw[0, :, 4], P[Y == 1].sum(0)) and np.array_equal(
        raw[0, :, 5], P[Y == 0].sum(0)
    )
    for key, v, r, off in blocks():
        assert np.array_equal(c0[off : off + len(v)].sum(0), c0[0])
    # Recompute group frequencies by patient resampling; do not sample arms independently.
    rng = np.random.default_rng(612309 + int(tag == "hold"))
    boot = np.empty((B, N, 4, 6))
    std = np.empty((B, N, 2, 3))
    for i in range(0, B, 50):
        block = []
        for j in range(i, i + 50):
            draws = rng.integers(n, size=n)
            w = np.bincount(draws, minlength=n).astype(float)
            a = aggregate(w)
            if j == 0:
                assert np.array_equal(a[0, 1].sum(0) @ act, P[draws][Y[draws] == 1].sum(0))
            block.append(a)
        t, m0, _ = extract(np.stack(block))
        boot[i : i + 50] = t
        std[i : i + 50] = m0
    path = dest / ("group_" + tag + ".npz")
    np.savez(
        path,
        point=point[0],
        boot=boot,
        standard=st[0],
        std=std,
        limits=limits,
        linked=int(linked[ix].sum()),
        internal=internal[ix].sum(0),
        **{k: v[0] for k, v in aux.items()},
    )
    print("Aggregate resampling complete", tag, n, B, "replicates", flush=True)


if __name__ == "__main__":
    X, Y, P, h, limits, linked, internal = patients()
    for tag, a in [("full", np.flatnonzero(Y >= 0)), ("hold", h[Y[h] >= 0])]:
        analyse(tag, a, X, Y, P, limits, linked, internal)
''',
    'comparison/paired_diagnoses.py': r'''"""Aggregate matched WCR and SL on the identical externally labelled records. Keep all arrays local."""

import sys, time, json, hashlib, os
from pathlib import Path
from sources import here, names_cuts
from weights import root

sys.path.insert(0, str(here.parent / "diagnoses"))
from l77_analysis import SITES, MAP, calc, evaluator, arr, out, pins, resource, sha

import numpy as np
from scipy.stats import rankdata


def readj(p):
    return json.loads(p.read_text("utf8"))


def atomic(p, obj):
    tmp = p.with_suffix(".writing")
    tmp.write_text(
        json.dumps(obj, allow_nan=False, ensure_ascii=False, default=lambda a: a.tolist()), "utf8"
    )
    tmp.replace(p)


def paired_path(n):
    return root / f"paired_{n}.json"


def inputs(n):
    assert n in SITES
    ann = readj(out / f"l77_{n}.json")
    ids = arr(n, "id")
    r = arr(n, "record")
    h = arr(n, "hold")
    q = arr(n, "sample")
    assert len(q) == 2500 and len(set(ids[h]) & set(ids[q])) == 0 and len(np.unique(h)) == len(h)
    assert ann["key"] == sha(r.tobytes())
    label, order, t = names_cuts()
    slmap = json.loads(resource("77_tasks_final.json"))
    tc = np.array(
        [[slmap[x]["SL_sens_spec_threshold"] if x in slmap else np.nan for x in label], t]
    )
    assert (
        np.isfinite(tc).sum(axis=1).tolist() == [76, 76] and np.isfinite(tc).all(axis=0).sum() == 75
    )
    meta = readj(root / f"wcr_{n}.json")
    assert meta["orderhash"] == sha(arr(n, "order").tobytes())
    a = np.stack(
        [
            np.load(p, mmap_mode="r", allow_pickle=False)
            for p in (out / f"pred77_{n}.npy", root / f"wcr_{n}.npy")
        ]
    )
    assert (
        a.shape == (2, len(ids), 4, 77)
        and a.min() >= 0
        and a.max() <= 1
        and len(ids) == len(ann["rows"]) == meta["n"]
    )
    return ann, ids, h, tc, a


def diagnostic(n, key):
    ann, ids, h, tc, a = inputs(n)
    tag, title, cols, de, cn, c0 = MAP[key]
    labels = de if n == "ptb" else cn
    y = np.array([any(c in r for c in labels) for r in ann["rows"]])
    levels = tc[:, cols[0]] if len(cols) == 1 else np.ones(2)
    assert levels[0] == c0
    if len(cols) == 1:
        p = a[:, :, :, cols[0]].astype(float)
    else:
        p = np.maximum(
            a[:, :, :, 15].astype(float) / tc[:, None, None, 15],
            a[:, :, :, 28].astype(float) / tc[:, None, None, 28],
        )
    return y, p, ids, h, levels


def paired(y, p, ids, c, seed):
    n = len(y)
    u, g = np.unique(ids, return_inverse=True)
    ncl = len(u)
    assert p.shape == (2, n, 4) and y.sum() > 0
    comp = [calc(y, z, ids, t) for z, t in zip(p, c)]
    point = np.array([r["point"] for r in comp])
    flip = np.array([(z[:, 0] >= t) != (z[:, 1] >= t) for z, t in zip(p, c)])
    # Cross-check point estimates for both models using tied ranks and cumulative precision.
    for i in (0, 1):
        for j, t in enumerate([0, 1, 3]):
            v = p[i, :, t]
            pos = y.sum()
            neg = n - pos
            auc = (rankdata(v)[y].sum() - pos * (pos + 1) / 2) / (pos * neg)
            order = np.argsort(-v)
            end = np.r_[np.diff(v[order]) != 0, True]
            tp = np.cumsum(y[order])[end]
            ap = np.sum(np.diff(np.r_[0, tp]) * tp / (np.flatnonzero(end) + 1)) / pos
            np.testing.assert_allclose([auc, ap], point[i, j, :2], rtol=0, atol=1.0e-11)
    base = dict(
        n=n,
        num=ncl,
        pos=int(y.sum()),
        threshold=c,
        point=point,
        changes=[a["counts"][0] for a in comp],
        overlap=[
            int((flip[0] & ~flip[1]).sum()),
            int((~flip[0] & flip[1]).sum()),
            int((flip[0] & flip[1]).sum()),
        ],
    )
    if not seed or y.sum() < 30:
        return base
    epoch = np.random.default_rng(seed)
    ev = [(evaluator(y, z[:, j], g), np.atleast_1d(t)) for z, t in zip(p, c) for j in [0, 1, 3]]
    reps = 5000
    res = np.zeros((reps, 2, 3, 5))
    deltaflip = np.empty(reps)
    fv = flip[1].astype(np.float64) - flip[0]
    for k in range(reps):
        w = np.bincount(epoch.integers(ncl, size=ncl), minlength=ncl).astype(float)
        if not w[g[y]].sum() or not w[g[~y]].sum():
            res[k] = np.nan
            continue
        res[k] = np.stack([fn(w, t) for fn, t in ev]).reshape(2, 3, 5)
        scale = w[g]
        deltaflip[k] = scale @ fv / scale.sum()
    valid = np.isfinite(res).all(axis=(1, 2, 3))
    assert valid.sum() >= 4950
    move = res[valid, :, 1:] - res[valid, :, :1]

    def ci(x):
        return np.moveaxis(np.percentile(x, [2.5, 97.5], axis=0), 0, -1)

    base.update(
        reps=int(valid.sum()),
        diff=ci(move),
        interaction=ci(move[:, 1] - move[:, 0]),
        fd=ci(deltaflip[valid]),
    )
    return base


def one(job):
    n, key = job
    tag = MAP[key][0]
    y, p, ids, h, c = diagnostic(n, key)
    full = paired(y, p, ids, c, None)
    held = paired(y[h], p[:, h], ids[h], c, 6061100 + 100 * SITES.index(n) + key)
    old = readj(out / f"l77_summary_{n}.json")[tag]
    for which, r in [("hold", held), ("full", full)]:
        assert r["changes"][0] == old[which]["counts"][0]
        np.testing.assert_allclose(
            r["point"][0], np.array(old[which]["point"])[:, :5], rtol=0, atol=1e-12
        )
    d = dict(full=full, hold=held)
    if n == "ptb" and tag == "LVH":
        review = np.asarray(readj(out / f"l77_{n}.json")["aux"], bool)
        d["human"] = paired(y[review], p[:, review], ids[review], c, None)
    return tag, d


def run(n):
    import concurrent.futures as cf

    path = root / f"wcr_{n}.npy"
    assert n in SITES
    while not path.exists():
        if "--wait" not in sys.argv:
            raise RuntimeError("No completed predictions")
        time.sleep(10)
    label, order, t = names_cuts()
    assert pins() == label
    ann, ids, h, tc, a = inputs(n)
    known = np.isfinite(tc).all(axis=0)
    counts = []
    for i in range(2):
        phases = []
        for u, v in [(0, 1), (0, 3), (2, 3)]:
            f = (a[i, :, u, :] >= tc[i]) != (a[i, :, v, :] >= tc[i])
            phases.append(
                dict(
                    by=f.sum(0),
                    any=int(f.any(1).sum()),
                    common=int(f[:, known].any(1).sum()),
                    total=int(f.sum()),
                )
            )
        counts.append(phases)
    meta = dict(n=len(ids), hold=len(h), counts=counts)
    del ann, ids, a, h
    jobs = [
        (n, k)
        for k, r in enumerate(MAP)
        if not ((n == "ningbo" and r[0] in ("AF", "AFL")) or (n != "ningbo" and r[0] == "AMI"))
    ]
    with cf.ProcessPoolExecutor(int(os.environ.get("WCR_STAT_WORKERS", "1"))) as pool:
        for tag, r in pool.map(one, jobs):
            print(n, tag, "done", flush=True)
            meta[tag] = r
    atomic(paired_path(n), meta)


if __name__ == "__main__":
    seq = [x for x in sys.argv[1:] if x in SITES]
    for site in seq or SITES:
        if not paired_path(site).exists():
            run(site)
''',
    'comparison/sources.py': r'''"""Immutable official source and label metadata. Use the thresholds for each specific model."""

from weights import root
from pathlib import Path
import io, hashlib, json, zipfile, ast, requests

here = Path(__file__).resolve().parent
meta = root / "source"
hwrev = "59ebac74eb13096e711fe7605658b7b7d66cf7b0"
fairrev = "980e705ce957c6f46b62f0ca2cfa2d846e112bae"
upstream = {
    "thresholds/wcr_77_classes_ecg_machine_diagnosis.json": "23c7fff26b65bd2f0926113f51b983264af8de61b3e9623fb5288e3d63486537",
    "utils/constants.py": "5143270f19882d4bcccc6d948df75176f2b4e55a9ea94fc6e53c1693b5f579ad",
    "data/ecg_signal_dataset.py": "f16b0b2c690e30f1eb152e6ce053dc27bc20055f438844c0cf9de2c8b2efffb9",
}


def load(k):
    meta.mkdir(parents=True, exist_ok=True)
    p = meta / Path(k).name
    if not p.exists():
        r = requests.get(
            "https://raw.githubusercontent.com/HeartWise-AI/DeepECG_Docker/" + hwrev + "/" + k,
            timeout=60,
        )
        r.raise_for_status()
        assert hashlib.sha256(r.content).hexdigest() == upstream[k]
        p.write_bytes(r.content)
    b = p.read_bytes()
    assert hashlib.sha256(b).hexdigest() == upstream[k]
    return b


def names_cuts():
    q = ast.parse(load("utils/constants.py"))

    def value(n):
        return next(
            ast.literal_eval(a.value)
            for a in q.body
            if isinstance(a, ast.Assign) and getattr(a.targets[0], "id", "") == n
        )

    names = value("ECG_PATTERNS")
    order = value("WCR_COLUMN_CONVERSION")
    assert len(names) == 77 and sorted(order) == list(range(77))
    info = json.loads(load("thresholds/wcr_77_classes_ecg_machine_diagnosis.json"))
    cut = [info[x]["threshold"] for x in names]
    assert [names[j] for j, c in enumerate(cut) if not 0 < c < 1] == ["Brugada"]
    return names, order, cut


def prepare():
    for k in upstream:
        load(k)
    names_cuts()
    r = requests.get(
        "https://codeload.github.com/HeartWise-AI/fairseq-signals/zip/" + fairrev, timeout=120
    )
    r.raise_for_status()
    assert (
        hashlib.sha256(r.content).hexdigest()
        == "b7e8cbaba2713bb01b2ae935c47f91b8db58b867c08990ad2d1341237053a8ac"
    )
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        for k in z.namelist():
            if k.endswith((".py", ".txt")) and "/fairseq_signals/" in k:
                p = here / "model_source" / ("/".join(k.split("/")[1:]))
                assert p.resolve().is_relative_to((here / "model_source").resolve())
                p.parent.mkdir(exist_ok=True, parents=True)
                if p.exists():
                    assert p.read_bytes() == z.read(k)
                else:
                    p.write_bytes(z.read(k))


if __name__ == "__main__":
    prepare()
''',
    'comparison/transformer.py': r'''"""Only PTB-XL, Shaoxing, Ningbo. WCR original and independently frozen pre-processing."""

import os, sys, contextlib, io, hashlib, json, time, gc
from pathlib import Path
from sources import names_cuts, here
from weights import validate, weights, root

sys.path[:0] = [
    str(here.parent / "validation"),
    str(here / "dependencies"),
    str(here / "model_source"),
]
os.environ["HF_HUB_OFFLINE"] = "1"
from engine import Engine, locked, sp, config, pub, memmap, np, audit
import torch
from omegaconf import OmegaConf
from fairseq_signals.models.classification.ecg_transformer_classifier import (
    ECGTransformerClassificationModel as Classifier,
)

SITES = ("ptb", "shaoxing", "ningbo")


def memory_check():
    if os.name != "nt":
        return
    import ctypes

    stat = (ctypes.c_ulonglong * 8)()
    while True:
        stat[0] = ctypes.sizeof(stat)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return
        if stat[4] > 750 * 1024**2:
            return
        audit(("pausing for commit headroom", int(stat[4] // 1024**2)))
        time.sleep(30)


def controls():
    torch.set_num_threads(2)
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def network():
    file = weights / "wcr_77_classes.pt"
    validate(file)
    s = torch.load(file, weights_only=True, map_location="cpu", mmap=True)
    cfg = OmegaConf.create(s["cfg"]["model"])
    assert (
        cfg._name == "ecg_transformer_classifier" and cfg.conv_feature_layers == "[(256, 2, 2)] * 4"
    )
    # Instantiate without reloading initial parameters. The complete fine-tuned encoder is loaded below.
    cfg.no_pretrained_weights = True
    with contextlib.redirect_stdout(io.StringIO()):
        net = Classifier.build_model(cfg, None).eval()
    net.load_state_dict(s["model"], strict=True)
    assert len(s["model"]) == 209 and sum(p.numel() for p in net.parameters()) == 90432461
    return net


class WCR(Engine):
    def __init__(self):
        controls()
        self.t = torch
        self.net = network().to("cuda").eval()
        self.order = torch.tensor(names_cuts()[1], device="cuda")
        self.graphs = {}
        self.use = os.getenv("PLAIN") != "1"
        self.ready = False

    def direct(self, x):
        logits = self.net.get_logits(self.net(source=x, padding_mask=None))
        return torch.index_select(torch.sigmoid(logits), 1, self.order)

    def infer(self, x):
        b = len(x)
        assert x.shape[1:] == (12, 2500)
        if self.use and b in (1, 32):
            if b not in self.graphs:
                self.graph(b)
            g, inp, out = self.graphs[b]
            inp.copy_(x)
            g.replay()
            return out.clone()
        return self.direct(x)

    def dual(self, x, batch=True, solo=True):
        with torch.inference_mode():
            z = torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).to("cuda")
            seq = []
            if batch:
                seq.append(self.infer(z))
            if solo:
                seq.append(torch.cat([self.infer(z[i : i + 1]) for i in range(len(x))]))
            a = torch.stack(seq, 1).cpu().numpy()
        assert np.isfinite(a).all()
        return a

    def check(self):
        a = np.random.default_rng(6001).normal(0, 0.1, (32, 12, 2500)).astype("float32")
        pred = self.dual(a)
        use = self.use
        self.use = False
        ref = self.dual(a)
        self.use = use
        assert np.max(abs(pred - ref)) < 2e-5
        t = time.monotonic()
        for _ in range(5):
            self.dual(a)
        audit(
            (
                "synthetic graph/eager",
                float(np.max(abs(pred - ref))),
                "seconds per 32",
                round((time.monotonic() - t) / 5, 3),
            )
        )


def score(net, t):
    assert t in SITES
    target = root / ("wcr_" + t + ".npy")
    if target.exists():
        return
    x = pub(t)
    one = pub(t, "single")
    ix = memmap(t + "_order")
    n = len(x)
    assert len(ix) == len(one) == n and np.array_equal(np.sort(ix), np.arange(n))
    cfg = config("ref_" + t)
    params = config("batch_" + t + "10000")
    ufile = target.with_suffix(".partial")
    state = target.with_suffix(".step")
    info = (
        json.loads(state.read_text())
        if state.exists() and ufile.exists()
        else dict(done=0, err=0.0, fixed=0.0, samples=0)
    )
    start = info["done"]
    A = np.lib.format.open_memmap(
        ufile, mode="r+" if start else "w+", dtype="float32", shape=(n, 4, 77)
    )
    cuts = np.array(names_cuts()[2], dtype=float)
    s = 0
    ts = time.monotonic()
    for bulk in params:
        end = s + bulk["n"]
        for i in range(s, end, 32):
            e = min(end, i + 32)
            if e <= start:
                continue
            memory_check()
            v = x[i:e]
            orig = locked(v, bulk)
            fix = locked(v, cfg)
            indiv = np.concatenate([locked(r[None], cfg) for r in v])
            assert np.array_equal(indiv, fix)
            A[i:e, 0] = net.dual(orig, solo=False)[:, 0]
            A[i:e, 1] = net.dual(one[i:e].copy(), batch=False)[:, 0]
            A[i:e, 2:] = net.dual(fix)
            if i == s or (i - s) % 2048 == 0 or e == end:
                use = net.use
                net.use = False
                ref = np.concatenate(
                    [
                        net.dual(orig, solo=False),
                        net.dual(one[i:e].copy(), batch=False),
                        net.dual(indiv),
                    ],
                    axis=1,
                )
                net.use = use
                err = float(np.max(abs(ref - A[i:e])))
                assert err < 2e-5 and not np.any((ref >= cuts) != (A[i:e] >= cuts))
                info["err"] = max(err, info["err"])
                info["samples"] += e - i
            if i == s or (i - s) % 512 == 0 or e == end:
                info["done"] = e
                A.flush()
                tmp = target.with_suffix(".check")
                tmp.write_text(json.dumps(info))
                tmp.replace(state)
                audit(("wcr", t, e, n, round((time.monotonic() - ts) / (e - start), 5)))
        s = end
    assert s == n and np.isfinite(A).all() and A.min() >= 0 and A.max() <= 1
    info.update(
        n=n,
        fixed=float(abs(A[:, 2] - A[:, 3]).max()),
        resume=start,
        orderhash=hashlib.sha256(ix.tobytes()).hexdigest(),
    )
    tmp = target.with_suffix(".tmp")
    with tmp.open("wb") as f:
        np.save(f, A[np.argsort(ix)], allow_pickle=False)
    target.with_suffix(".json").write_text(json.dumps(info))
    tmp.replace(target)
    del A
    ufile.unlink()
    audit(("complete", t))


if __name__ == "__main__":
    net = WCR()
    net.check()
    if "--check" not in sys.argv:
        for site in SITES:
            score(net, site)
''',
    'comparison/verify_encoder.py': r'''"""Compare the reference two-checkpoint path with the strict complete-state loader in FP32."""

import logging
import torch
from unittest.mock import patch
from transformer import (
    Path,
    SITES,
    config,
    contextlib,
    controls,
    gc,
    hashlib,
    io,
    json,
    locked,
    memmap,
    names_cuts,
    network,
    np,
    pub,
    root,
    validate,
    weights,
)
from fairseq_signals.utils import checkpoint_utils
from heads_fetch import model_file


def check():
    controls()
    logging.disable(logging.INFO)
    for p in ["wcr_77_classes.pt", "base_ssl.pt"]:
        validate(weights / p)
    torchload = torch.load

    def load_tensors(f, *args, **kwargs):
        path = Path(f.name if hasattr(f, "name") else f)
        assert path.resolve() in [
            (weights / p).resolve() for p in ("wcr_77_classes.pt", "base_ssl.pt")
        ]
        state = torchload(path, map_location="cpu", weights_only=True, mmap=True)
        assert state["cfg"]["model"]["conv_feature_layers"] == "[(256, 2, 2)] * 4"
        return state

    with contextlib.redirect_stdout(io.StringIO()), patch.object(torch, "load", load_tensors):
        original, _, _ = checkpoint_utils.load_model_and_task(
            str(weights / "wcr_77_classes.pt"),
            arg_overrides={"model_path": str(weights / "base_ssl.pt")},
            suffix="",
        )
    original.eval()
    print("Reference model loaded", flush=True)

    def digest(net):
        return {
            k: hashlib.sha256(v.detach().cpu().contiguous().numpy().tobytes()).hexdigest()
            for k, v in net.state_dict().items()
        }

    A = digest(original)
    assert len(A) == 209
    names, order, t = names_cuts()

    def scores(net, z):
        with torch.inference_mode():
            l = net.get_logits(net(source=z, padding_mask=None))
            return torch.sigmoid(l)[:, order].numpy()

    probes = []
    for site in SITES:
        X = pub(site)[:4]
        y = [
            locked(X, config("batch_" + site + "10000")[0]),
            pub(site, "single")[:4].copy(),
            locked(X, config("ref_" + site)),
        ]
        for a in y:
            probes.append(torch.from_numpy(a.copy()))
    points = [scores(original, z) for z in probes]
    npar = sum(p.numel() for p in original.parameters())
    mode = type(original.encoder).__name__
    del original
    gc.collect()
    alt = network()
    assert digest(alt) == A
    ref = np.concatenate(points)
    altp = np.concatenate([scores(alt, z) for z in probes])
    err = float(np.max(abs(altp - ref)))
    assert err < 2e-5 and np.array_equal(altp >= t, ref >= t)
    _, order0, _ = names_cuts()
    saved = []
    for site in SITES:
        rows = memmap(site + "_order")[:4]
        s = np.load(root / f"wcr_{site}.npy", mmap_mode="r", allow_pickle=False)
        saved.extend([s[rows, j] for j in [0, 1, 3]])
    g = np.concatenate(saved)
    delta = float(np.max(abs(g - ref)))
    changed = int(((g >= t) != (ref >= t)).sum())
    assert delta < 1e-4
    del alt
    gc.collect()
    sl = torch.jit.load(str(model_file("multi")), map_location="cpu")
    nsl = sum(x.numel() for x in sl.parameters())
    v = dict(
        same_state=len(A),
        error=err,
        n=len(ref),
        nsl=nsl,
        nwcr=npar,
        mode=mode,
        device_delta=delta,
        device_changed=changed,
        torch=str(torch.__version__),
    )
    print(v, flush=True)
    (root / "model_check.json").write_text(json.dumps(v))


if __name__ == "__main__":
    check()
''',
    'comparison/weights.py': r'''"""Fetch only public, immutable WCR artifacts and validate every byte before use."""

import os, hashlib, requests, time
from pathlib import Path

root = Path(os.environ["MIMIC_ROOT"]) / "comparison_results"
weights = root / "weights"
rev = "1a29567e09e8ba38c6ad830e94b8e01f1057989f"
files = {
    "wcr_77_classes.pt": (
        1085275502,
        "e96da3efb61270e2387edb7edb9a291a75f17427e70af8ffb808ae60295fd332",
    ),
    "base_ssl.pt": (1090680436, "39985e904bfcc4e3fa58f3e631d84598c7228bfa821a3279109dc2e05f54383c"),
}


def validate(p):
    n, h = files[p.name]
    assert p.stat().st_size == n
    with p.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == h


def fetch(name):
    weights.mkdir(exist_ok=True, parents=True)
    p = weights / name
    if p.exists():
        validate(p)
        return
    part = p.with_suffix(".part")
    n, h = files[name]
    url = f"https://huggingface.co/heartwise/wcr_77_classes/resolve/{rev}/{name}"
    for i in range(8):
        r = part.stat().st_size if part.exists() else 0
        if r == n:
            break
        try:
            with requests.get(
                url + ("?download=true" if i % 2 else ""),
                stream=True,
                timeout=(20, 90),
                headers={"Range": f"bytes={r}-"} if r else {},
            ) as a:
                if a.status_code == 200:
                    r = 0
                elif a.status_code == 206:
                    assert a.headers["Content-Range"].startswith(f"bytes {r}-")
                else:
                    print(name, "HTTP", a.status_code, flush=True)
                    a.raise_for_status()
                with part.open("ab" if r else "wb") as f:
                    for q in a.iter_content(1024 * 1024):
                        f.write(q)
                        if f.tell() // 100000000 > r // 100000000:
                            print(name, f.tell(), flush=True)
                            r = f.tell()
        except requests.RequestException as e:
            print(type(e).__name__, flush=True)
            time.sleep(3)
    assert part.stat().st_size == n
    with part.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == h
    part.replace(p)
    print("Verified", name, flush=True)


if __name__ == "__main__":
    for name in files:
        fetch(name)
''',
    'diagnoses/additional_tests.py': r'''"""Post hoc replication of the complete acceptance gates for the five static controls."""

from local_cache import F, hashlib, memmap, np
from stats_inference import paired, SEED


def inputs():
    h = memmap("mimic_hold")
    y = memmap("y")[h]
    u = y >= 0
    f = F / "controls.npy"
    if not f.exists():
        assert (F / "engineering.step").read_text() == "24941"
        f = F / "engineering.part"
    x = np.load(f, mmap_mode="r")
    s = np.column_stack((memmap("mimic_orig")[h, 0], x[h, 1:10:2]))[u].astype(float).T.copy()
    assert s.shape == (6, 21910)
    return y[u], s, hashlib.sha256(s.tobytes()).hexdigest()


if __name__ == "__main__":
    y, p, s = inputs()
    t = paired(p, y, 5000, False)
    np.savez(F / "alternative_results.npz", point=t["point"], ci=t["ci"], digest=s)
    print("Paired results saved")
''',
    'diagnoses/check77.py': r'''"""Recompute classification point estimates by an independent midrank formulation."""

from l77_analysis import MAP, arr, out, SITES
import numpy as np
import json
from scipy.stats import rankdata


def metrics(y, p, c):
    pos = y.sum()
    neg = len(y) - pos
    auc = (rankdata(p)[y].sum() - pos * (pos + 1) / 2) / (pos * neg)
    order = np.argsort(-p)
    end = np.r_[p[order][1:] != p[order][:-1], True]
    tp = np.cumsum(y[order])[end]
    den = np.flatnonzero(end) + 1
    ap = np.sum(np.diff(np.r_[0, tp]) * tp / den) / pos
    hi = p >= c
    return np.array([auc, ap, hi[y].mean(), 1 - hi[~y].mean(), (hi != y).mean()])


def verify():
    checked = 0
    for site in SITES:
        data = json.loads((out / ("l77_" + site + ".json")).read_text("utf8"))
        known = json.loads((out / ("l77_summary_" + site + ".json")).read_text("utf8"))
        pred = np.load(out / ("pred77_" + site + ".npy"), allow_pickle=False).astype(float)
        for key, _, js, de, cn, cut in MAP:
            if "full" not in known.get(key, {}):
                continue
            labels = de if site == "ptb" else cn
            y = np.array([any(c in r for c in labels) for r in data["rows"]])
            p = (
                pred[:, :, js[0]]
                if len(js) == 1
                else np.maximum(pred[:, :, 15] / 0.074, pred[:, :, 28] / 0.010)
            )
            for split, index in [("full", np.arange(len(y))), ("hold", arr(site, "hold"))]:
                actual = np.stack([metrics(y[index], p[index, k], cut) for k in (0, 1, 3)])
                np.testing.assert_allclose(
                    actual, np.array(known[key][split]["point"])[:, :5], atol=1e-12, rtol=0
                )
                checked += len(actual)
    assert checked == 156
    print("Verified", checked, "external metric sets by independent rank calculations.")


if __name__ == "__main__":
    verify()
''',
    'diagnoses/companion_batches.py': r'''"""Hold each probe and its position constant. Change only other members of large batches."""

from local_cache import (
    F,
    arr,
    audit,
    chunks,
    config,
    json,
    keep,
    logjson,
    memmap,
    mode_masks,
    np,
    ordered,
    read,
    results,
    sp,
    sys,
    time,
)
from public_signals import summary


def design():
    k, r, z, y = read()
    q = np.array(results("qrs", k), float)[:, 0]
    assert np.array_equal(memmap("mimic_id"), [int(key[0]) for key in k])
    site = np.array([a["ecgsite"] for a in r])
    h = memmap("mimic_hold")
    ward = h[site[h] == "ward"]
    T = ward[ordered(memmap("mimic_id")[ward], "ward5")[:1024]]
    assert len(T) == len(set(T)) == 1024
    rand = np.setdiff1d(np.arange(len(y)), T)
    icu = np.flatnonzero(site == "ICU")
    ed = np.flatnonzero(site == "ED")
    lower = np.nanquantile(q[icu], 0.25)
    upper = np.nanquantile(q[ed], 0.75)
    pools = [rand, rand, icu, ed, icu[q[icu] <= lower], ed[q[ed] >= upper]]
    peer = np.empty((4, 6, 968), int)
    rng = np.random.default_rng(530123)
    for i in range(4):
        for j, group in enumerate(pools):
            assert not set(group) & set(T)
            peer[i, j] = rng.choice(group, 968, replace=False)
    keep("mix_targets", T)
    keep("mix_peer", peer)
    logjson("mix_design", dict(sizes=list(map(len, pools)), lower=lower, upper=upper))
    audit(("probe and partner pools", len(T), list(map(len, pools))))


def wave_bank(ix, k):
    # Restrict all local wave access to the original screen; protect the temporary file.
    x = memmap("mimic")
    dest = F / f"mix_{k}.temp"
    v = np.lib.format.open_memmap(dest, "w+", shape=(len(ix), 12, 2500), dtype="float32")
    for b in chunks(np.arange(len(ix)), 48):
        v[b] = sp._mv(x, ix[b])
    v.flush()
    return v, dest


def prep():
    if not (F / "mix_design.json").exists():
        design()
    t = arr("mix_targets").reshape(4, 8, 32)
    p = arr("mix_peer")
    for k in range(4):
        if (F / f"companion_config_{k}.json").exists():
            continue
        ix = np.unique(np.r_[p[k].ravel(), t[k].ravel()])
        x, tmp = wave_bank(ix, k)
        u = np.searchsorted(ix, t[k])
        v = np.searchsorted(ix, p[k])
        assert np.array_equal(ix[v], p[k])
        out = []
        for j in range(6):
            for size in (256, 1000):
                dest = np.empty((size, 12, 2500), np.float32)
                dest[32:] = x[v[j, : size - 32]]
                for b in range(8):
                    dest[:32] = x[u[b]]
                    cfg = summary(dest, 0, size)
                    out.append(dict(draw=k, probe=b, j=j, size=size, cfg=cfg))
                    if b == 0 and j in [0, 4, 5]:
                        ids = np.r_[t[k, b], p[k, j, : size - 32]]
                        assert len(np.unique(ids)) == size and len(ids) == size
                        # Compare bounded implementation to the original array implementation.
                        original = dest.reshape(size, 12, 2500, 1)
                        from public_signals import sp

                        y = np.empty((size, 12, 5000), np.float32)
                        y[:, :, ::2] = original[:, :, :, 0]
                        y[:, :, 1::2] = 0
                        ref = []
                        a, y0 = next(sp.cleaned(y, np.arange(size), step=32, audit=ref))
                        assert cfg == ref[0]
                        clean = sp._flatten(
                            sp._scaled(dest[:32], np.float32(cfg["scale"])), mode_masks(cfg)
                        )
                        np.testing.assert_array_equal(y0, clean)
                        del y
                del dest
            audit(("composition settings", k, j, len(out)))
        keep(f"companion_waveforms_{k}", x[u])
        logjson(f"companion_config_{k}", out)
        del x
        tmp.unlink()


def run(net):
    while not all((F / f"companion_config_{k}.json").exists() for k in range(4)):
        if "--wait" not in sys.argv:
            raise ValueError("Missing configurations")
        time.sleep(15)
    from engine import locked

    a = np.empty((4, 8, 32, 2, 6, 2), float)
    scales = np.empty((4, 8, 2, 6))
    bcfg = config("ref_mimic")
    for k in range(4):
        x = arr(f"companion_waveforms_{k}")
        for line in json.loads((F / f"companion_config_{k}.json").read_text("utf8")):
            i = line["probe"]
            j = line["j"]
            l = int(line["size"] == 1000)
            cfg = line["cfg"]
            v = x[i]
            scales[k, i, l, j] = cfg["scale"]
            a[k, i, :, l, j, 0] = net.run(locked(v, cfg), False)
            a[k, i, :, l, j, 1] = net.run(locked(v, bcfg), False)
    assert np.max(np.ptp(a[..., 1].reshape(1024, 12), axis=1)) == 0
    keep("mix_scores", a.reshape(1024, 2, 6, 2))
    keep("mix_scales", scales.reshape(32, 2, 6))
    audit("Composition replay complete")


if __name__ == "__main__":
    prep()
''',
    'diagnoses/companion_limit.py': r'''"""Additional composition experiment at the 10,000-record upstream cap. Only 32-record network calls."""

from local_cache import (
    F,
    arr,
    audit,
    chunks,
    config,
    json,
    keep,
    logjson,
    memmap,
    np,
    read,
    results,
    sp,
    summarise,
)
from engine import locked, Engine


class WaveBank:
    """One sequential read. Encode in memory and verify exact bitwise decoding for each block."""

    def __init__(self):
        x = memmap("mimic")
        self.code = np.empty((len(x), 12, 2500), np.int16)
        self.extra = {}
        for ii in chunks(np.arange(len(x)), 64):
            a = sp._mv(x, ii)
            q = np.clip(np.rint(a * 1000), -32768, 32767).astype(np.int16)
            self.code[ii] = q
            diff = (q.astype(np.float32) / np.float32(1000)).view(np.uint32) != a.view(np.uint32)
            for i in np.flatnonzero(diff.any(axis=(1, 2))):
                ix = np.flatnonzero(diff[i])
                self.extra[ii[i]] = (ix, a[i].ravel()[ix].copy())
            assert np.array_equal(self.decode(ii).view(np.uint32), a.view(np.uint32))
        audit(("full precision bank", len(x)))

    def decode(self, ii):
        y = self.code[ii].astype(np.float32) / np.float32(1000)
        for j, i in enumerate(ii):
            if i in self.extra:
                ix, v = self.extra[i]
                y[j].ravel()[ix] = v
        return y

    def __getitem__(self, key):
        ii, a, b = key
        assert a == slice(None) and b == slice(None, None, 2)
        return self.decode(ii)


def build():
    k, rows, _, y = read()
    sid = memmap("mimic_id")
    assert np.array_equal(sid, [int(a[0]) for a in k])
    site = np.array([r["ecgsite"] for r in rows])
    t = arr("mix_targets").ravel()
    assert np.all(site[t] == "ward") and len(np.unique(t)) == len(t) == 1024
    q = np.array(results("qrs", k), float)[:, 0]
    src = np.setdiff1d(np.arange(len(y)), t)
    rng = np.random.default_rng(5310000)

    def pool(mask):
        return rng.permutation(src[mask[src]])

    ic = pool(site == "ICU")
    ed = pool(site == "ED")
    threshold = json.loads((F / "mix_design.json").read_text("utf8"))
    low = ic[q[ic] <= threshold["lower"]]
    high = ed[q[ed] >= threshold["upper"]]
    other = pool(~np.isin(site, ["ICU", "ED"]))
    finite = pool(np.isfinite(q))
    ranked = finite[np.argsort(q[finite], kind="stable")]
    assert len(ranked) >= 2 * 8976
    tests = [rng.permutation(src)[:8976] for _ in range(2)]
    for n, aa, bb in [(1200, ic, ed), (1200, low, high), (4608, ic, ed)]:
        assert min(len(aa), len(bb)) >= n
        for ss in (aa, bb):
            tests.append(np.r_[ss[:n], other[: 8976 - n]])
    tests.extend([rng.permutation(ranked[:8976]), rng.permutation(ranked[-8976:])])
    assert all(len(x) == 8976 and len(np.unique(sid[np.r_[t, x]])) == 10000 for x in tests)
    settings = []
    x = WaveBank()
    for j, xid in enumerate(tests):
        ix = np.r_[t, xid]
        now = summarise([(x, ix)])
        assert now["n"] == 10000
        settings.append(
            dict(
                cfg=now,
                med=float(np.nanmedian(q[xid])),
                changed=len(np.setdiff1d(xid, tests[j - 1])) if j % 2 else 0,
            )
        )
        audit(("cap batch", j + 1, "of", len(tests)))
    keep("probes_capacity", x.decode(t))
    logjson("capacitysettings", settings)


def run():
    t = arr("mix_targets").ravel()
    x = arr("probes_capacity")
    for k in range(4):
        assert np.array_equal(
            x[k * 256 : k * 256 + 256], arr("companion_waveforms_" + str(k)).reshape(256, 12, 2500)
        )
    cfgs = json.loads((F / "capacitysettings.json").read_text("utf8"))
    ref = config("ref_mimic")
    net = Engine()
    # Use direct, deterministic 32-row forwards only. Neither CUDA tracing nor single-row checks are needed.
    net.use = False

    def f32(a, c):
        assert len(a) == 32
        return net.run(locked(a, c), False).astype(float)

    def variants(v, a, b):
        return np.array(
            [
                f32(v, c)
                for c in (a, b, {**a, "scale": b["scale"]}, {**b, "scale": a["scale"]}, ref, ref)
            ]
        )

    cap = np.empty((5, 6, 1024))
    for i in range(5):
        a, b = [cfgs[j]["cfg"] for j in [i * 2, i * 2 + 1]]
        for u in chunks(np.arange(len(t)), 32):
            cap[i][:, u] = variants(x[u], a, b)
    v0 = arr("mix_scores")
    assert np.max(abs(cap[:, 4:] - v0[None, None, :, 0, 0, 1])) < 2e-5
    assert not np.any((cap[:, 4:] >= 0.197) != (v0[None, None, :, 0, 0, 1] >= 0.197))
    assert np.max(np.ptp(cap[:, 4:].reshape(10, 1024), axis=0)) == 0
    keep("capacity", cap)
    # Attribute the existing six comparisons to conditional exchange of scale or of bands.
    comp = np.empty((2, 3, 6, 1024))
    for k in range(4):
        val = arr("companion_waveforms_" + str(k))
        specs = json.loads((F / ("companion_config_" + str(k) + ".json")).read_text("utf8"))
        look = {(v["probe"], v["size"], v["j"]): v["cfg"] for v in specs}
        for i, z in enumerate(val):
            for s, size in enumerate((256, 1000)):
                for j in range(3):
                    a, b = [look[(i, size, 2 * j + e)] for e in (0, 1)]
                    start = (k * 8 + i) * 32
                    comp[s, j, :, start : start + 32] = variants(z, a, b)
    expected = v0[:, :, :, 0].transpose(1, 2, 0).reshape(2, 3, 2, 1024)
    diff = np.max(np.abs(comp[:, :, :2] - expected))
    assert diff < 2e-5 and np.array_equal(comp[:, :, :2] >= 0.197, expected >= 0.197)
    assert np.max(np.ptp(comp[:, :, 4:].reshape(-1, 1024), axis=0)) == 0
    keep("small_batches", comp)
    audit(("composition recheck", float(diff), "threshold changes", 0))


if __name__ == "__main__":
    if not (F / "capacitysettings.json").exists():
        build()
    run()
''',
    'diagnoses/composition.py': r'''"""Paired switches after replacing other records in a batch."""

from local_cache import F, arr, json, logjson, memmap, np
from stats_inference import C


def jfile(n):
    return json.loads((F / (n + ".json")).read_text("utf8"))


def cnt(a, b):
    return int(((a >= C) != (b >= C)).sum())


def pct(a, n):
    return f"{a:,}/{n:,} ({a / n:.2%})"


def signed(x, k):
    return f"{x:+.{k}f}".replace("-", "−")


def cap_stats():
    cap = arr("capacity")
    cross = arr("small_batches")
    t = arr("mix_targets").ravel()
    y = memmap("y")[t]
    eligible = y >= 0
    assert (len(y), eligible.sum(), y[eligible].sum()) == (1024, 1002, 188)
    initial = arr("mix_scores")[:, :, :, 0].transpose(1, 2, 0).reshape(2, 3, 2, 1024)
    assert np.array_equal(cross[:, :, :2] >= C, initial >= C)
    details = jfile("capacitysettings")
    lbl = [
        "Random to random",
        "Replace 1,200 · ICU → Emergency",
        "Replace 1,200 · Low-amplitude ICU to high-amplitude emergency",
        "Replace 4,608 · ICU → Emergency",
        "Replace 8,976 · Low to high amplitude",
    ]
    small = ["Random to random", "ICU → Emergency", "Low-amplitude ICU to high-amplitude emergency"]
    records = []
    states = []
    factor = []
    v = []
    for batch, title, grid in [(256, small, cross[0]), (1000, small, cross[1]), (10000, lbl, cap)]:
        for j, text in enumerate(title):
            a, b, s, h, fa, fb = grid[j]
            assert np.array_equal(fa, fb)

            def flip(q):
                return (a >= C) != (q >= C)

            f = flip(b)
            dn = int((f & (a >= C)).sum())
            up = int(f.sum()) - dn

            def misses(u):
                return int(((u < C) & (y == 1)).sum())

            def false(u):
                return int(((u >= C) & (y == 0)).sum())

            new = int((f & eligible & ((a >= C) == y)).sum())
            back = int((f & eligible & ((b >= C) == y)).sum())
            assert new - back == misses(b) + false(b) - misses(a) - false(a)
            assert new + back == int(f[eligible].sum())
            factor.append(
                [
                    f"{batch:,}",
                    text,
                    *[int(flip(q).sum()) for q in (s, h, b)],
                    *[f"{np.abs(q - a).mean():.5f}" for q in (s, h, b)],
                    cnt(fa, fb),
                ]
            )
            if batch == 10000:
                aa, bb = details[2 * j : 2 * j + 2]
                v.append(int(f.sum()))
                d = b - a
                records.append(
                    [
                        text,
                        f"{bb['changed']:,}",
                        pct(int(f.sum()), 1024),
                        f"{dn} / {up}",
                        signed(d.mean(), 5),
                        f"{abs(d).mean():.5f}",
                        f"{np.percentile(abs(d), 95):.5f}",
                        f"{new} / {back}",
                        f"{new - back:+d}",
                    ]
                )
                states.append(
                    [
                        text,
                        f"{aa['med']:.3f} → {bb['med']:.3f}",
                        f"{aa['cfg']['scale']:.5f} → {bb['cfg']['scale']:.5f}",
                        f"{misses(a)} → {misses(b)}",
                        f"{false(a)} → {false(b)}",
                    ]
                )
    return records, states, factor, v


def mix():
    fired = arr("mix_scores")
    q = fired[:, :, :, 0]
    scales = arr("mix_scales")
    desc = jfile("mix_design")
    target = arr("mix_targets").ravel()
    assert len(target) == len(np.unique(target)) == 1024
    assert np.max(np.ptp(fired[:, :, :, 1].reshape(1024, -1), axis=1)) == 0
    y = memmap("y")[target]
    m = y >= 0
    tags = [
        "Random A",
        "Random B",
        "ICU",
        "Emergency",
        "ICU low amplitude",
        "High-amplitude emergency",
    ]
    pairs = [(0, 1), (2, 3), (4, 5), (0, 4), (0, 5)]
    tbl = []
    other = []
    rates = []
    main = []
    for j, size in enumerate([256, 1000]):
        v = q[:, j]
        freq = []
        for k, t in enumerate(tags):
            a = v[:, k]
            fp = int(((a >= C) & (y == 0)).sum())
            fn = int(((a < C) & (y == 1)).sum())
            other.append(
                [
                    f"{size:,}",
                    t,
                    desc["sizes"][k],
                    f"{scales[:, j, k].mean():.5f}",
                    f"{a.mean():.5f}",
                    pct(int((a >= C).sum()), len(a)),
                    fn,
                    fp,
                    fn + fp,
                ]
            )
        for k, l in pairs:
            a, b = v[:, k], v[:, l]
            d = b - a
            f = (a >= C) != (b >= C)
            dn = int(((a >= C) & (b < C)).sum())
            up = int(f.sum()) - dn
            loss = int((m & f & ((a >= C) == y)).sum())
            gain = int((m & f & ((b >= C) == y)).sum())
            t = f.reshape(4, -1).mean(1)
            tbl.append(
                [
                    f"{size:,}",
                    tags[k] + " → " + tags[l],
                    pct(int(f.sum()), len(a)),
                    f"{dn} / {up}",
                    signed(d.mean(), 5),
                    f"{np.abs(d).mean():.5f}",
                    f"{np.percentile(abs(d), 95):.5f}",
                    f"{loss} / {gain}",
                    f"{t.min():.2%}–{t.max():.2%}",
                ]
            )
            freq.append(f.mean())
            if k == 4:
                main.append([int(f.sum()), dn, up, abs(d).mean(), loss - gain])
        rates.append(freq)

    return dict(matched_pairs=tbl, conditions=other, frequencies=rates)


if __name__ == "__main__":
    details, states, factors, counts = cap_stats()
    logjson(
        "companion_changes",
        dict(
            large_batches=details, settings=states, component_changes=factors, small_batches=mix()
        ),
    )
''',
    'diagnoses/hypertrophy.py': r'''"""Exploratory German LVH cross-over triggered by the first external results.
Fixed spectral masks are positively homogeneous; verify both endpoints against the GPU replay.
"""

from local_cache import arr, audit, config, keep, logjson, memmap, mode_masks, np, sp
from public_signals import pub
from speed import session
from heads_fetch import model_file
from scipy.special import expit


def run():
    net = session(model_file("multi").with_name("multi.onnx"), 2)
    x = pub("ptb")
    one = pub("ptb", "single")
    ix = memmap("ptb_order")
    p = arr("pred77_ptb")[ix, :, :].astype(float)
    a = np.empty((len(ix), 4))

    def score(v):
        q = net.run(
            None, {"x": np.ascontiguousarray(v, dtype=np.float32) * np.float32(1 / 0.0048)}
        )[0]
        return expit(q[:, 12])

    s = 0
    for cfg in config("batch_ptb10000"):
        end = s + cfg["n"]
        sc = np.float32(cfg["scale"])
        for j in range(s, end, 32):
            k = slice(j, min(j + 32, end))
            v = x[k]
            f = one[k]
            si = np.array([sp._power(row[None, 0]) for row in v], dtype="float32")[:, None, None]
            raw = sp._flatten(sp._scaled(v, sc), mode_masks(cfg))
            alt = sp._flatten(sp._scaled(v, si), mode_masks(cfg))
            fixed = f * (sc / si)
            if (j - s) % 2048 == 0:
                audit(("cross check", j))
                for i, row in enumerate(v[:2]):
                    direct, cf = sp._single(row[None], fast=True)
                    assert abs(cf["scale"] - si[i, 0, 0]) < 1e-6
                    assert np.max(abs(direct[0] - f[i])) < 2e-6
                    z = sp._flatten(sp._scaled(row[None], sc), mode_masks(cf))
                    np.testing.assert_allclose(fixed[i], z[0], rtol=1e-5, atol=2e-5)
            a[k] = np.stack([score(raw), score(alt), score(fixed), score(f)], 1)
        s = end
    assert s == len(x)
    diff = abs(p[:, 0:2, 12] - a[:, [0, 3]])
    assert np.max(diff) < 2e-5
    logjson(
        "lvh_test",
        dict(
            maxdiff=diff.max(),
            flips=int(((p[:, :2, 12] >= 0.063) != (a[:, [0, 3]] >= 0.063)).sum()),
        ),
    )
    keep("lvh_counter", a[np.argsort(ix)])
    audit(("complete LVH", diff.max()))


if __name__ == "__main__":
    run()
''',
    'diagnoses/l77_analysis.py': r'''"""External labels. Fixed signal scores and operating points.
Run l77_extract.py before this module. The default entry point prepares the official dictionary pins only.
"""

from l77_extract import SITES, arr, ast, checked_bytes, csv, io, json, np, out, sha, sys
import requests, time

B = 5000
SL = "59ebac74eb13096e711fe7605658b7b7d66cf7b0"
CHL = "e2a75fc01f729cb74cc4e853e054ce81e28381fc"
PINS = {
    "77_tasks_final.json": (
        "HeartWise-AI/DeepECG_Docker/" + SL + "/thresholds/",
        "5be7f7a15dddd2e516033807ae4a594c25e344d6139a7981d01e954e1c7e244a",
    ),
    "dx_mapping_scored.csv": (
        "physionetchallenges/evaluation-2021/" + CHL + "/",
        "fad13ad9f7ca230e7e6392ac8a264cb7cd157879525129f964c5f708eabb41d0",
    ),
    "dx_mapping_unscored.csv": (
        "physionetchallenges/evaluation-2021/" + CHL + "/",
        "ce53c9e35406e922f1634a38bb13c31e8cf7603291641a16c201d8e679f4fe94",
    ),
}


def resource(name):
    path = out / ("l77_" + name)
    url, h = PINS[name]
    if not path.exists():
        a = requests.get("https://raw.githubusercontent.com/" + url + name, timeout=(10, 90))
        a.raise_for_status()
        assert sha(a.content) == h
        path.write_bytes(a.content)
    assert sha(path.read_bytes()) == h
    return path.read_text("utf-8-sig")


MAP = [
    (
        "AFU",
        "Atrial fibrillation or flutter",
        (15, 28),
        ("AFIB", "AFLT"),
        (164889003, 164890007),
        1.0,
    ),
    ("RBBB", "Right bundle branch block", (22,), ("CRBBB",), (59118001, 713427006), 0.126),
    ("PVC", "Premature ventricular complex", (19,), ("PVC",), (427172004, 17338001), 0.049),
    ("PAC", "Premature atrial complex", (27,), ("PAC",), (284470004, 63593006), 0.037),
    ("AVB", "First-degree atrioventricular block", (26,), ("1AVB",), (270492004,), 0.071),
    ("LVH", "Left ventricular hypertrophy", (12,), ("LVH",), (164873001,), 0.063),
    ("LBBB", "Left bundle branch block", (6,), ("CLBBB",), (164909002, 733534002), 0.068),
    ("AF", "Atrial fibrillation", (15,), ("AFIB",), (164889003,), 0.074),
    ("AFL", "Atrial flutter", (28,), ("AFLT",), (164890007,), 0.010),
    ("AMI", "Acute infarction code", (69,), (), (57054005,), 0.009),
]


def pins():
    cfg = json.loads(resource("77_tasks_final.json"))
    lab = next(
        ast.literal_eval(t.value)
        for t in ast.parse(checked_bytes("src/hw_constants.py")).body
        if isinstance(t, ast.Assign)
        and any(getattr(j, "id", "") == "ECG_PATTERNS" for j in t.targets)
    )
    assert len(cfg) == 83 and len(lab) == 77 and set(lab).difference(cfg) == {"Acute pericarditis"}
    dictionary = {}
    for name in list(PINS)[1:]:
        for row in csv.DictReader(io.StringIO(resource(name))):
            dictionary[int(row["SNOMEDCTCode"])] = row["Abbreviation"]
    print("Pinned label codes and operating points", flush=True)
    for key, _, js, _, cn, t in MAP:
        cuts = [cfg[lab[j]]["SL_sens_spec_threshold"] for j in js]
        assert cuts == ([0.074, 0.010] if key == "AFU" else [t])
        print(key, [lab[j] for j in js], cuts, [dictionary[q] for q in cn])
    return lab


def counts(y, p, u, f):
    # True positives, false positives, sensitivity, specificity, total error.
    b = p >= f
    a = y.astype(bool)
    tp = int(np.sum(a & b))
    fp = int(np.sum(~a & b))
    return [tp, fp, tp / a.sum(), 1 - fp / (~a).sum(), np.mean(a != b)]


def change(y, p, q, u, f):
    a, b = p >= f, q >= f
    hit = a != b
    down = a & ~b
    up = ~a & b
    loss = hit & (a == y)
    gain = hit & (b == y)
    groups = [len(np.unique(u[hit & m])) for m in (y, ~y, np.ones(len(y), bool))]
    assert int(loss.sum() - gain.sum()) == round((np.mean(b != y) - np.mean(a != y)) * len(y))
    return [int(down.sum()), int(up.sum()), int(loss.sum()), int(gain.sum()), *groups]


def evaluator(y, p, groups):
    # Weighted paired rank statistics, ties processed together and zero-weight rows ignored.
    jp = np.flatnonzero(y)
    jn = np.flatnonzero(~y)
    jp = jp[np.argsort(-p[jp], kind="stable")]
    jn = jn[np.argsort(-p[jn], kind="stable")]
    a = -p[jp]
    b = -p[jn]
    r = np.searchsorted(a, a, "right")
    l0 = np.searchsorted(b, a, "left")
    r0 = np.searchsorted(b, a, "right")
    vp = groups[jp]
    vn = groups[jn]

    def eval(w, cut):
        wp = w[vp]
        wn = w[vn]
        pp = np.empty(len(wp) + 1)
        nn = np.empty(len(wn) + 1)
        pp[0] = nn[0] = 0.0
        np.cumsum(wp, out=pp[1:])
        np.cumsum(wn, out=nn[1:])
        sp = pp[-1]
        sn = nn[-1]
        if sp <= 0 or sn <= 0:
            return np.full(8, np.nan)
        tp = pp[r]
        fp = nn[r0]
        roc = 1.0 - ((fp + nn[l0]) @ wp) * (0.5 / (sp * sn))
        ap = (tp / np.maximum(1, tp + fp)) @ wp / sp
        tp = pp[np.searchsorted(a, -cut, "right")]
        fp = nn[np.searchsorted(b, -cut, "right")]
        return np.r_[
            roc, ap, np.column_stack([tp / sp, 1.0 - fp / sn, ((sp - tp) + fp) / (sp + sn)]).ravel()
        ]

    return eval


def calc(y, P, ids, f, ref=None, nboot=0, seed=0):
    # Four modes in file. Fixed batch is for technical comparisons only.
    assert P.shape == (len(y), 4) and len(ids) == len(y) and np.isfinite(P).all()
    if not y.any() or y.all():
        raise ValueError("Missing event class")
    g, u = np.unique(ids, return_inverse=True)
    compare = [(0, 1), (0, 3), (2, 3)]
    out = dict(n=len(y), total=len(g), pos=int(y.sum()), f=f)
    cut = [f]
    if ref is not None:
        ry, rp = ref
        nq = len(ry)
        eligible = np.flatnonzero(~ry)
        idx = eligible[np.argsort(rp[eligible])]

        def cal(w):
            v = np.cumsum(w[idx])
            if v[-1] == 0:
                raise ValueError("Empty negative reference")
            return rp[idx[np.searchsorted(v, np.ceil(v[-1] * 0.95))]]

        cut.append(cal(np.ones(nq)))
        out.update(nRefNeg=len(eligible), f95=cut[-1])
    cut = np.array(cut)
    ev = [evaluator(y, P[:, j], u) for j in (0, 1, 3)]

    def assess(w, fc):
        return np.stack([func(w, fc) for func in ev])

    met = assess(np.ones(len(g)), cut)
    for j, s in enumerate([0, 1, 3]):
        for i, c in enumerate(cut):
            np.testing.assert_allclose(
                met[j, 2 + 3 * i : 5 + 3 * i], counts(y, P[:, s], ids, c)[2:], rtol=0, atol=1.0e-12
            )
    out["point"] = met
    out["counts"] = [[change(y, P[:, i], P[:, j], ids, t) for i, j in compare] for t in cut]
    if nboot:
        rng = np.random.default_rng(seed)
        rc = np.random.default_rng(seed + 1000)
        boot = np.empty((nboot, 3, 8))
        tc = np.empty(nboot)
        for b in range(nboot):
            w = np.bincount(rng.integers(len(g), size=len(g)), minlength=len(g)).astype(float)
            v = np.bincount(rc.integers(nq, size=nq), minlength=nq)
            tc[b] = cal(v)
            boot[b] = assess(w, np.asarray([f, tc[b]]))
        keep = np.isfinite(boot).all(axis=(1, 2))
        assert keep.sum() >= 0.99 * nboot
        boot = boot[keep]
        out["ci"] = np.percentile(boot[:, 1:] - boot[:, 0:1], [2.5, 97.5], axis=0)
        out["ref_ci"] = np.percentile(tc, [2.5, 97.5])
        out["valid"] = int(keep.sum())
    return out


def smoke():
    rng = np.random.default_rng(20261230)
    y = np.array([0, 0, 1, 1, 1, 0, 0, 1, 0], bool)
    p = np.array([0.1, 0.2, 0.2, 0.3, 0.2, 0.4, 0.1, 0.1, 0.1])
    group = np.array([0, 1, 2, 2, 3, 4, 5, 5, 5])
    fn = evaluator(y, p, group)
    for i in range(20):
        w = rng.integers(0, 4, 6)
        q = np.repeat(p, w[group])
        z = np.repeat(y, w[group])
        if not np.any(z) or np.all(z):
            continue
        a = q[z, None] - q[~z][None, :]
        target = [np.mean((a > 0) + 0.5 * (a == 0)), np.mean([z[q >= i].mean() for i in q[z]])]
        for f in (0.2, 0.3):
            target += counts(z, q, None, f)[2:]
        np.testing.assert_allclose(
            fn(w.astype(float), np.array([0.2, 0.3])), target, rtol=0, atol=1e-12
        )
    n = 13000
    f = 0.64
    y = rng.random(n) < 0.08
    P = rng.random((n, 4))
    ids = np.arange(n) // 2
    t = time.time()
    v = calc(y, P, ids, f, (y[:2500], P[:2500, 0]), 200)
    assert v["valid"] == 200
    print("smoke", round(time.time() - t, 3), v["point"].shape)


def save(p, obj):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(obj, ensure_ascii=False, allow_nan=False, default=lambda a: a.tolist()), "utf8"
    )
    tmp.replace(p)


def run(name, nt=1):
    f = out / ("pred77_" + name + ".npy")
    if not f.exists():
        raise FileNotFoundError(name)
    data = json.loads((out / ("l77_" + name + ".json")).read_text("utf8"))
    ids = arr(name, "id")
    r = arr(name, "record")
    h = arr(name, "hold")
    q = arr(name, "sample")
    assert (
        sha(r.tobytes()) == data["key"] and len(set(ids[h]) & set(ids[q])) == 0 and len(q) == 2500
    )
    labels = data["rows"]
    n = len(ids)
    values = np.load(f, allow_pickle=False).astype(float)
    assert (
        values.shape == (n, 4, 77)
        and np.isfinite(values).all()
        and values.min() >= 0
        and values.max() <= 1
    )
    assert len(labels) == n and all(labels)
    summary = dict(n=n, held=len(h))
    for i, (key, desc, js, de, cn, cut) in enumerate(MAP):
        if key == "AMI" and name != "ningbo":
            continue
        codes = de if name == "ptb" else cn
        Y = np.array([any(c in row for c in codes) for row in labels])
        P = (
            values[:, :, js[0]]
            if len(js) == 1
            else np.maximum(values[:, :, 15] / 0.074, values[:, :, 28] / 0.010)
        )
        item = dict(
            maxAbs=float(np.max(abs(P[:, 2] - P[:, 3]))),
            tech=[int(np.sum((P[:, j] >= cut) != (P[:, i] >= cut))) for j, i in ((0, 1), (2, 3))],
            pos=int(Y.sum()),
        )
        if name == "ningbo" and key in ("AF", "AFL"):
            summary[key] = item
            continue
        item["full"] = calc(Y, P, ids, cut)
        if name == "ptb":
            human = np.asarray(data["aux"], bool)
            item["human"] = calc(Y[human], P[human], ids[human], cut)
            if key in ("LBBB", "RBBB"):
                alt = "ILBBB" if key == "LBBB" else "IRBBB"
                z = Y | np.array([alt in row for row in labels])
                item["plus"] = calc(z, P, ids, cut)
        ice = 2026123080 + 100 * SITES.index(name) + i
        item["hold"] = calc(
            Y[h], P[h], ids[h], cut, (Y[q], P[q, 0]), B if Y[h].sum() >= 30 else 0, ice
        )
        summary[key] = item
        print(time.strftime("%H:%M:%S"), name, key, "paired analysis complete", flush=True)
    save(out / ("l77_summary_" + name + ".json"), summary)


if __name__ == "__main__":
    smoke()
    pins()
    for site in sys.argv[1:]:
        assert site in SITES
        run(site)
''',
    'diagnoses/l77_extract.py': r'''"""Input label verification and extraction. No call to any model. Aggregate logs only."""

import os, sys, re, ast, io, csv, json, zipfile, hashlib
from pathlib import Path
from collections import Counter

for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[k] = "1"
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "validation"))
sys.path.insert(0, str(here.parent / "cohort"))
import numpy as np
from full_qc import ROOT, CH, bounds, sha, get_hosted, manifest
from models.prepare import checked_bytes

out = ROOT.parent / "diagnosis_results"
out.mkdir(exist_ok=True)
SITES = ("ptb", "shaoxing", "ningbo")


def arr(name, k):
    return np.load(ROOT / (name + "_" + k + ".npy"), allow_pickle=False)


def code(x):
    dx = [
        i.split(b":", 1)[1].strip().replace(b" ", b"")
        for i in x.splitlines()
        if i.replace(b" ", b"").lower().startswith(b"#dx:")
    ]
    return (
        tuple(sorted(set(int(v) for v in dx[0].split(b",") if v)))
        if len(dx) == 1 and re.fullmatch(rb"\d+(?:,\d+)*", dx[0])
        else ()
    )


def load_ptb():
    name = "ptb"
    z = zipfile.ZipFile(ROOT / "ptb.zip")
    index = manifest(True)

    def fetch(k):
        f = next(i for i in z.namelist() if i.endswith("/" + k))
        b = z.read(f)
        assert sha(b) == index[k]
        return b.decode("utf-8-sig")

    sm = fetch("scp_statements.csv")
    rows = csv.DictReader(io.StringIO(fetch("ptbxl_database.csv")))
    rec = arr(name, "record")
    ids = arr(name, "id")
    data = {int(Path(r["filename_hr"]).name[:5]): r for r in rows}
    assert len(data) == 21799 and all(
        int(float(data[i]["patient_id"])) == j for i, j in zip(rec, ids)
    )
    vals = [ast.literal_eval(data[i]["scp_codes"]) for i in rec]
    human = np.array([data[i]["validated_by_human"].lower() == "true" for i in rec])
    counts = Counter(k for v in vals for k in v)
    print(
        name,
        len(vals),
        sum(not v for v in vals),
        int(human.sum()),
        dict(sorted(counts.items())),
        flush=True,
    )
    print(
        "positive diagnostic likelihoods: ",
        {
            s: dict(Counter(v[s] for v in vals if s in v))
            for s in ("LVH", "CLBBB", "CRBBB", "1AVB", "AFIB", "AFLT")
        },
    )
    assert all(k in sm for k in counts)
    return vals, human


def load_ch(name):
    _, items, index, cross = bounds(name)
    ix, heads, sample = cross
    z = zipfile.ZipFile(ROOT / "china.zip")
    m = {i.split("/", 1)[1]: i for i in z.namelist() if not i.endswith("/")}
    dname = "ConditionNames_SNOMED-CT.csv"
    bb = z.read(m[dname])
    stated = [
        line.split()[0]
        for line in (ROOT / "ecg_manifest.txt").read_text("ascii").splitlines()
        if line.rstrip().endswith(dname)
    ]
    assert stated == [sha(bb)]
    codes = set(
        int(l.split(",")[-1])
        for l in bb.decode("utf-8-sig").splitlines()
        if l and l.split(",")[-1].isdigit()
    )
    names = {t[1]: s for s, t in items.items()}
    rec = arr(name, "record")
    assert np.array_equal(arr(name, "id"), rec)
    vals = {}
    checks = matches = nondx = 0
    diffs = Counter()
    freq = Counter()
    for i in rec:
        s = names[i]
        hp = items[s][0][0]
        b = z.read(m[hp])
        assert sha(b) == index[hp]
        v = code(b)
        vals[int(i)] = v
        freq.update(v)
        if s in sample and s in heads:
            other = get_hosted(CH, "challenge-2021", heads[s], ix[heads[s]])
            u = code(other.read_bytes())
            checks += 1
            matches += int(v == u and bool(u))
            nondx += int(not u)
            diffs.update(set(v) ^ set(u))
    print(
        name,
        len(vals),
        sum(not v for v in vals.values()),
        "compare",
        checks,
        matches,
        nondx,
        "differences",
        dict(diffs),
        "unmapped",
        set(freq) - codes,
        "counts",
        dict(sorted(freq.items())),
        flush=True,
    )
    return [vals[i] for i in rec], (checks, matches, nondx)


def extract():
    vals, h = load_ptb()
    for name in SITES:
        if name != "ptb":
            vals, h = load_ch(name)
        idx = arr(name, "record")
        obj = {"rows": vals, "aux": list(map(int, h)), "key": sha(idx.tobytes())}
        p = out / ("l77_" + name + ".json")
        p.write_text(json.dumps(obj), "utf-8")


if __name__ == "__main__":
    extract()
''',
    'diagnoses/local_cache.py': r'''"""Local input paths and checks for complete writes."""

import os, sys, time, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation"))
from reference_sets import (
    audit as audit,
    base,
    chunks as chunks,
    config as config,
    estimate as estimate,
    hashlib as hashlib,
    memmap as memmap,
    mode_masks as mode_masks,
    names as names,
    np,
    ordered as ordered,
    read as read,
    results as results,
    sp as sp,
    summarise as summarise,
)

F = base / "diagnosis_results"
F.mkdir(exist_ok=True)


def keep(n, a):
    dst = F / (n + ".npy")
    tmp = dst.with_suffix(".tmp")
    with tmp.open("wb") as f:
        np.save(f, a, allow_pickle=False)
    tmp.replace(dst)


def arr(n):
    return np.load(F / (n + ".npy"), mmap_mode="r", allow_pickle=False)


def logjson(n, a):
    (F / (n + ".json")).write_text(
        json.dumps(a, ensure_ascii=False, allow_nan=False, default=lambda v: v.tolist()), "utf8"
    )
''',
    'diagnoses/outcome.py': r'''"""Aggregate-only severity and mortality among missed screening cases."""

from pathlib import Path
import sys, datetime as dt

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / n) for n in ["validation", "screening", "cohort"]]
from performance import read, results, C, ref_flag
from cohort import hosp, icu, m, get
import json
from stats_profiles import wilson
import numpy as np


def collect():
    keys, rows, z, y = read()
    q = np.asarray(results("qrs", keys), float)
    locked = np.asarray([s["locked_single"] for s in results("ablate", keys)], float)
    hold = np.array([not ref_flag(k) for k in keys])
    assert hold.sum() == 22452
    batch = z["sl"] >= C
    single = z["single"] >= C
    assert np.isfinite(locked).all() and np.isfinite(z["sl"] + z["single"]).all()
    low = y == 1
    assert (y >= 0).sum() == 24334 and low.sum() == 4644 and (low & hold).sum() == 4189
    assert np.array_equal(low, np.asarray([r["e"].hi <= 40 for r in rows]))
    ward = np.array([r["ecgsite"] == "ICU" for r in rows])
    assert np.array_equal(ward, np.array([bool(r["ecg_ICU"]) for r in rows]))
    limb = q[:, 2] < 0.5
    missed = low & batch & ~single
    gained = low & ~batch & single
    stable_yes = low & batch & single
    stable_no = low & ~batch & ~single
    assert sum(missed) == 249 and sum(gained) == 153
    assert (missed & ward).sum() - (gained & ward).sum() == 64
    assert (missed & limb).sum() - (gained & limb).sum() == 48
    assert np.array_equal(np.stack((missed, gained, stable_yes, stable_no)).sum(0), low)
    states = [
        ("Newly missed", missed),
        ("Newly detected", gained),
        ("Detected in both modes", stable_yes),
        ("Missed in both modes", stable_no),
    ]
    strata = [
        ("All low EF", low),
        ("ICU at acquisition", low & ward),
        ("All six limb leads low", low & limb),
    ]
    _, _, db, *_ = get("enriched.pkl")
    targets = {keys[j][0]: j for j in np.flatnonzero(low)}
    # Verify that the cached intervals use the present version of both clinical tables.
    for filename, kind, source in [(hosp / "admissions.csv.gz", "adm", db[2]), (icu, "icu", db[0])]:
        verified = m.stays(filename, kind, targets)
        assert all(verified.get(sid, []) == source.get(sid, []) for sid in targets)
    dod = {}
    for row, idx in m.rows(hosp / "patients.csv.gz", "subject_id dod"):
        sid = m.uid(row[idx["subject_id"]])
        if sid not in targets:
            continue
        date = row[idx["dod"]].strip()
        assert sid not in dod
        dod[sid] = dt.date.fromisoformat(date[:10]) if date else None
    assert set(dod) == set(targets)
    admissions = {}
    for row, idx in m.rows(
        hosp / "admissions.csv.gz",
        "subject_id hadm_id admittime dischtime deathtime hospital_expire_flag",
    ):
        sid = m.uid(row[idx["subject_id"]])
        if sid not in targets:
            continue
        aid = row[idx["hadm_id"]].strip()
        flag = row[idx["hospital_expire_flag"]].strip()
        dtm = m.stamp(row[idx["deathtime"]])
        assert (sid, aid) not in admissions and flag in ("0", "1")
        admissions[sid, aid] = int(flag), dtm
    strict = np.array([r["e"].hi <= 30 for r in rows])
    possible = np.array([r["e"].lo <= 30 for r in rows])
    assert np.all(~strict | possible)
    u = {
        s: np.zeros(len(y), dtype=bool)
        for s in [
            "adm",
            "deadhosp",
            "anyicu",
            "same",
            "timeline",
            "death30",
            "covered",
            "correct_time",
            "after0",
            "ttecovered",
            "tte30",
            "badflag",
            "baddate",
            "before",
            "misslink",
            "ambig",
            "lastvalid",
            "consistent",
            "exactday",
            "badmort",
        ]
    }
    for sid, j in targets.items():
        r = rows[j]
        ec = r["q"][0]
        te = r["e"].t
        assert ec < te <= ec + dt.timedelta(hours=24)
        day = ec.date()
        tday = te.date()
        dd = dod[sid]
        match = m.hit(db[2], sid, te)
        u["misslink"][j] = not match
        u["ambig"][j] = len(match) > 1
        valid = db[2].get(sid, [])
        last = max((a[1].date() for a in valid), default=None)
        end = last + dt.timedelta(days=365) if last else None
        u["lastvalid"][j] = bool(last)
        u["before"][j] = bool(dd and dd < day)
        badtime = False
        if len(match) == 1:
            start, endtime, _, aid = match[0]
            flag, dtm = admissions[sid, aid]
            n = m.hit(db[2], sid, ec)
            u["same"][j] = len(n) == 1 and n[0][3] == aid
            assert u["same"][j] == (r["same"] == 1)
            u["adm"][j] = True
            u["deadhosp"][j] = bool(flag)
            u["anyicu"][j] = any(q[3] == aid for q in db[0].get(sid, ()))
            u["badflag"][j] = bool(flag) != bool(dtm)
            u["baddate"][j] = bool(flag) and (not dd or not dtm or dd != dtm.date())
            badtime = bool(dtm and dtm < ec)
            u["timeline"][j] = bool(dtm and dtm < te)
            u["consistent"][j] = not (
                u["baddate"][j] or u["badflag"][j] or u["timeline"][j] or (dd and dd < tday)
            )
            u["badmort"][j] = bool(
                dtm
                and ec <= dtm
                and (dtm.date() - day).days <= 30
                and not (dd and 0 <= (dd - day).days <= 30)
            )
        u["correct_time"][j] = not badtime and not u["before"][j]
        u["covered"][j] = bool(end and end >= day + dt.timedelta(days=30) and u["correct_time"][j])
        u["death30"][j] = bool(dd and 0 <= (dd - day).days <= 30 and u["correct_time"][j])
        u["after0"][j] = bool(dd and 0 < (dd - day).days <= 30 and u["correct_time"][j])
        u["exactday"][j] = bool(dd and (dd - day).days == 30 and u["correct_time"][j])
        u["ttecovered"][j] = bool(
            end
            and end >= tday + dt.timedelta(days=30)
            and not (dd and dd < tday)
            and not u["timeline"][j]
        )
        u["tte30"][j] = bool(dd and 0 <= (dd - tday).days <= 30 and u["ttecovered"][j])
    assert np.all(u["adm"].astype(int) + u["misslink"] + u["ambig"] == low.astype(int))
    return (
        dict(
            u,
            low=low,
            icu=ward,
            limb=limb,
            strict=strict,
            possible=possible,
            hold=hold,
            repaired=locked >= C,
        ),
        states,
        strata,
    )


def rate(event, group, interval=False):
    numerator = int((group & event).sum())
    denominator = int(group.sum())
    if denominator < 10:
        return "Suppressed"
    p, lo, hi = wilson(numerator, denominator) * 100
    txt = f"{numerator:,}/{denominator:,} ({p:.1f}%)"
    if interval:
        txt += f" [{max(0, lo):.1f}, {min(100, hi):.1f}]"
    return txt


def summaries(d, states, strata):
    missed, gained, yes, no = [q[1] for q in states]
    low, icu, limb = [q[1] for q in strata]
    crossing = d["possible"] & ~d["strict"]
    hospgroup = d["adm"]
    coverage = d["covered"]
    assert tuple(g.sum() for _, g in states) == (249, 153, 3230, 1012)
    assert (
        (missed & icu).sum(),
        (missed & limb).sum(),
        (gained & icu).sum(),
        (gained & limb).sum(),
    ) == (113, 54, 49, 6)
    assert tuple(
        (missed & v).sum()
        for v in (
            d["strict"],
            crossing,
            hospgroup,
            d["deadhosp"],
            coverage,
            d["death30"] & coverage,
        )
    ) == (121, 21, 229, 37, 248, 49)
    assert tuple(
        (missed & limb & v).sum()
        for v in (hospgroup, d["deadhosp"], coverage, d["death30"] & coverage)
    ) == (50, 15, 54, 18)
    assert tuple(
        (missed & icu & v).sum()
        for v in (hospgroup, d["deadhosp"], coverage, d["death30"] & coverage)
    ) == (112, 21, 113, 26)
    assert not d["badmort"].any()
    assert tuple((g & d["hold"] & d["repaired"]).sum() for _, g in states) == (218, 5, 2914, 5)
    assert tuple((g & d["hold"]).sum() for _, g in states) == (225, 139, 2919, 906)
    change = []
    for name, g in strata:
        total = g.sum()
        loss = (g & missed).sum()
        gain = (g & gained).sum()
        change.append(
            [
                name,
                f"{total:,}",
                rate(~(missed | yes), g),
                rate(~(gained | yes), g),
                f"{loss:,}",
                f"{gain:,}",
                f"+{loss - gain:,}",
                f"+{100 * (loss - gain) / total:.2f}",
            ]
        )
    rows = [("All low EF", low)] + states
    for lab, sg in strata[1:]:
        for s, g in states:
            if (g & sg).sum() >= 10:
                rows.append((lab + " · " + s, sg & g))
    obs = []
    intervals = []
    care = []
    time = []
    for name, g in rows:
        adm = g & hospgroup
        covered = g & coverage
        obs.append(
            [
                name,
                f"{g.sum():,}",
                rate(d["strict"], g),
                rate(d["icu"], g),
                rate(d["anyicu"], adm),
                rate(d["deadhosp"], adm),
                rate(d["death30"], covered),
            ]
        )
        intervals.append(
            [
                name,
                rate(d["strict"], g, True),
                f"{(crossing & g).sum():,}",
                f"{100 * d['strict'][g].mean():.1f}–{100 * d['possible'][g].mean():.1f}%",
                rate(d["strict"], g & ~crossing),
                rate(d["icu"], g, True),
                rate(d["anyicu"], adm, True),
            ]
        )
        care.append(
            [
                name,
                rate(d["deadhosp"], adm, True),
                rate(d["deadhosp"], g & d["same"]),
                rate(d["deadhosp"], g & d["consistent"]),
                rate(d["death30"], covered, True),
            ]
        )
        time.append(
            [
                name,
                rate(d["death30"], g & d["correct_time"]),
                rate(d["death30"], covered),
                rate(d["after0"], covered),
                rate(d["death30"] & ~d["exactday"], covered),
                rate(d["tte30"], g & d["ttecovered"]),
            ]
        )
    check = []
    for name, g in states:
        h = g & d["hold"]
        check.append(
            [
                name,
                f"{h.sum():,}",
                rate(d["repaired"], h),
                rate(~d["repaired"], h),
                rate(d["repaired"], h & d["strict"]),
                rate(d["repaired"], h & d["death30"] & coverage),
            ]
        )

    return dict(
        reclassification=change,
        observed=obs,
        severity=intervals,
        admission=care,
        timing=time,
        holdout=check,
        timing_counts={
            "death_before_ecg": int(d["before"].sum()),
            "covered": int(coverage.sum()),
            "incomplete": int((low & d["correct_time"] & ~coverage).sum()),
        },
    )


if __name__ == "__main__":
    data = summaries(*collect())
    import os

    out = Path(os.environ["MIMIC_ROOT"]) / "diagnosis_results"
    out.mkdir(exist_ok=True, parents=True)
    (out / "outcomes.json").write_text(json.dumps(data, indent=2), encoding="utf8")
''',
    'diagnoses/paired_full.py': r'''"""Paired contrasts across the full evaluation set."""

from l77_analysis import B, MAP, SITES, arr, calc, evaluator, json, np, out, save, sha, smoke, time
import concurrent.futures as cf


def run_task(task):
    n, k = task
    key, desc, indices, de, cn, cut = MAP[k]
    data = json.loads((out / ("l77_" + n + ".json")).read_text("utf8"))
    rec = arr(n, "record")
    ids = arr(n, "id")
    assert sha(rec.tobytes()) == data["key"]
    y = np.array([any(c in row for c in (de if n == "ptb" else cn)) for row in data["rows"]])
    src = np.load(out / ("pred77_" + n + ".npy"), allow_pickle=False, mmap_mode="r")
    p = (
        src[:, :, indices[0]].astype(float)
        if len(indices) == 1
        else np.maximum(src[:, :, 15].astype(float) / 0.074, src[:, :, 28].astype(float) / 0.010)
    )
    a = calc(y, p, ids, cut)
    orig = json.loads((out / ("l77_summary_" + n + ".json")).read_text("utf8"))[key]["full"]
    assert orig["n"] == a["n"] and orig["pos"] == a["pos"] and orig["counts"] == a["counts"]
    np.testing.assert_allclose(orig["point"], a["point"], rtol=0, atol=1e-12)
    if y.sum() >= 30:
        patients, grp = np.unique(ids, return_inverse=True)
        nf = len(patients)
        fn = [evaluator(y, p[:, j], grp) for j in (0, 1, 3)]
        rng = np.random.default_rng(2026124080 + 100 * SITES.index(n) + k)
        reps = np.empty((B, 3, 5))
        f = np.array([cut])
        for b in range(B):
            w = np.bincount(rng.integers(nf, size=nf), minlength=nf).astype(float)
            # If either class is lost skip that replicate, as in the main audit.
            if w[grp[y]].sum() == 0 or w[grp[~y]].sum() == 0:
                reps[b] = np.nan
            else:
                reps[b] = np.stack([g(w, f) for g in fn])
        reps = reps[np.isfinite(reps).all(axis=(1, 2))]
        assert len(reps) >= 0.99 * B
        a["ci"] = np.percentile(reps[:, 1:] - reps[:, 0:1], [2.5, 97.5], axis=0)
        a["valid"] = len(reps)
    save(out / ("full77_" + n + "_" + key + ".json"), a)
    return n, key


def jobs():
    return [
        (n, k)
        for n in SITES
        for k, row in enumerate(MAP)
        if not ((n == "ningbo" and row[0] in ("AF", "AFL")) or (n != "ningbo" and row[0] == "AMI"))
    ]


def run_all():
    smoke()
    pending = jobs()
    assert len(pending) == 26
    with cf.ProcessPoolExecutor(3) as pool:
        futures = [pool.submit(run_task, job) for job in pending]
        for i, f in enumerate(cf.as_completed(futures)):
            print(time.strftime("%H:%M:%S"), i + 1, f.result(), flush=True)


if __name__ == "__main__":
    run_all()
''',
    'diagnoses/preprocessing.py': r'''"""Single and mini-batch forward replay of simple controls and crossed source components."""

from local_cache import F, keep, logjson
from engine import Engine, audit, chunks, config, memmap, mode_masks, names, np, pair, sp, sys, time
from concurrent.futures import ThreadPoolExecutor
from scipy.signal import iirnotch, filtfilt
from companion_batches import run as mixture


def designs():
    local = config("ref_mimic")
    c = []
    for src in names[1:]:
        foreign = config("ref_" + src)
        # First use the visiting scalar and local bands; then the reverse.
        c.extend(
            [{**local, "scale": foreign["scale"]}, {**foreign, "scale": local["scale"]}, foreign]
        )
    return c


def run(net):
    if (F / "controls.npy").exists():
        return
    x = memmap("mimic")
    h = memmap("mimic_hold")
    ix = np.arange(len(x))
    sub = np.ones(len(ix), bool)
    sub[h] = False
    assert sub.sum() == 2489
    cfg = config("ref_mimic")
    scale = np.float32(cfg["scale"])
    bands = {**cfg, "scale": 1.0}
    B, A = iirnotch(60.0, 30.0, fs=250.0)

    def notch(a):
        return np.ascontiguousarray(
            filtfilt(B, A, a, axis=-1, padtype="odd", padlen=9), dtype=np.float32
        )

    # Ten columns from five explicitly stable alternative paths, plus six hybrids and three visiting scores.
    cd = designs()
    store = F / "engineering.part"
    step = F / "engineering.step"
    start = int(step.read_text()) if store.exists() and step.exists() else 0
    a = np.lib.format.open_memmap(
        store, mode="r+" if start else "w+", shape=(len(ix), 19), dtype="float32"
    )
    for i in range(start, len(ix), 32):
        ids = ix[i : i + 32]
        m = sp._mv(x, ids)
        z = notch(m)
        alone = np.concatenate([notch(row[None]) for row in m])
        assert np.array_equal(z, alone)
        # Both scalar-only and raw controls have no adaptive spectral transform.
        for j, clean in enumerate([m, z, m * scale, z * scale]):
            a[ids, 2 * j : 2 * j + 2] = net.run(clean)
        a[ids, 8:10] = pair(m, bands, net)

        if i % 1024 == 0 or i + 32 >= len(ix):
            a.flush()
            step.write_text(str(i + len(ids)))
            audit(("controls", i + len(ids), len(ix)))
    assert np.isfinite(a[:, :10]).all()

    # Compute every crossed configuration using the reference CPU spectral code.
    def block(g):
        m = sp._mv(x, g)
        scs = {}
        ys = []
        for cfg0 in cd:
            factor = np.float32(cfg0["scale"])
            if factor not in scs:
                scs[factor] = sp._scaled(m, factor)
            ys.append(sp._flatten(scs[factor], mode_masks(cfg0)))
        return g, ys

    stage = F / "exact.step"
    offset = int(stage.read_text()) if stage.exists() and start else 0
    with ThreadPoolExecutor(3) as pool:
        for j in range(offset, len(ix), 512):
            for g, ys in pool.map(block, chunks(ix[j : j + 512], 32)):
                for k, clean in enumerate(ys):
                    a[g, 10 + k] = net.run(clean, False)
            a.flush()
            stage.write_text(str(j + len(ix[j : j + 512])))
            audit(("exact", j + len(ix[j : j + 512]), len(ix)))
    assert np.isfinite(a).all()
    diff = []
    for j, src in enumerate(names[1:]):
        col = a[h, 12 + 3 * j].astype(float)
        ref = memmap("mimic_" + src).astype(float)
        mx = float(abs(col - ref).max())
        changes = int(((col >= 0.197) != (ref >= 0.197)).sum())
        assert mx < 2e-5
        diff.append([mx, changes])
    logjson("controls_check", dict(exact=9 * len(ix), source_check=diff))
    keep("controls", a)
    del a
    store.unlink()
    audit(("controls complete", len(ix), diff))


if __name__ == "__main__":
    if "--wait" in sys.argv:
        while not (F / "pred77_ningbo.npy").exists():
            time.sleep(15)
    net = Engine()
    net.check()
    if all((F / f"companion_config_{k}.json").exists() for k in range(4)):
        mixture(net)
    run(net)
    if not (F / "mix_scores.npy").exists():
        mixture(net)
''',
    'diagnoses/recheck_pairs.py': r'''"""Recompute all reference-refit and engineering confidence intervals without overwriting the originals."""

import transfer as engine
from local_cache import F, np, json
from pathlib import Path
from tempfile import TemporaryDirectory


def check():
    _, _, y, _, yr, _, _, x, xr = engine.raw()
    saved = json.loads((F / "shifts.json").read_text("utf8"))
    intercepts, intervals = engine.shifts(x, y, xr, yr)
    np.testing.assert_allclose(intercepts, saved["offs"], rtol=0, atol=1e-10)
    np.testing.assert_allclose(intervals, saved["ci"], rtol=0, atol=1e-10)
    print("Passed paired threshold refit, all three sources and methods.", flush=True)
    with TemporaryDirectory(prefix="paired_check_", dir=F) as folder:
        original = engine.F
        try:
            engine.F = Path(folder)
            engine.ablate()
        finally:
            engine.F = original
        with (
            np.load(Path(folder) / "ablation.npz", allow_pickle=False) as a,
            np.load(F / "ablation.npz", allow_pickle=False) as b,
        ):
            assert set(a.files) == set(b.files)
            for k in a.files:
                if a[k].dtype.kind in ("b", "i"):
                    assert np.array_equal(a[k], b[k])
                else:
                    np.testing.assert_allclose(a[k], b[k], rtol=0, atol=1.0e-10)
    print("Passed engineering point estimates, bootstrap and paired contrasts.", flush=True)


if __name__ == "__main__":
    check()
''',
    'diagnoses/single_record.py': r'''"""Single-record scaling without dynamic filtering."""

from local_cache import F, keep
from engine import Engine, audit, memmap, np, sp, sys, time

if __name__ == "__main__":
    if "--wait" in sys.argv:
        while not (F / "controls.npy").exists():
            time.sleep(15)
    net = Engine()
    net.check()
    x = memmap("mimic")
    h = memmap("mimic_hold")
    out = np.zeros((len(h), 2), np.float32)
    for i in range(0, len(h), 32):
        ids = h[i : i + 32]
        m = sp._mv(x, ids)
        q = np.array([sp._power(v[None, 0, :]) for v in m], np.float32)
        w = sp._scaled(m, q[:, None, None])
        np.testing.assert_array_equal(
            w, np.concatenate([sp._scaled(row[None], s) for row, s in zip(m, q)])
        )
        out[i : i + len(m)] = net.run(w)
        if i % 4096 == 0:
            audit(("per-record scale", i))
    keep("single_record", out)
    audit("scale only complete")
''',
    'diagnoses/supervised.py': r'''"""Full eligible diagnostic-head replay. Only version-locked official TorchScript weights."""

from local_cache import F, keep, logjson
from engine import Engine, audit, config, locked, memmap, names, np, pair, pub
from heads_fetch import model_file


class Multi(Engine):
    def __init__(self):
        super().__init__()
        self.net = self.t.jit.load(str(model_file("multi")), map_location="cuda").eval()
        self.check()

    def direct(self, x):
        return self.t.sigmoid(self.net(x * (1 / 0.0048)))

    def run(self, x, both=True):
        t = self.t
        with t.inference_mode():
            z = t.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).to("cuda")
            b = len(z)
            if b == 32 and self.use:
                if b not in self.graphs:
                    self.graph(b)
                g, inp, y = self.graphs[b]
                inp.copy_(z)
                g.replay()
                batched = y.clone()
            else:
                batched = self.direct(z)
            if both:
                if self.use:
                    if 1 not in self.graphs:
                        self.graph(1)
                    g, inp, y = self.graphs[1]
                    solo = t.empty((b, 77), device="cuda")
                    for i in range(b):
                        inp.copy_(z[i : i + 1])
                        g.replay()
                        solo[i : i + 1].copy_(y)
                else:
                    solo = t.cat([self.direct(v[None]) for v in z])
                ans = t.stack((batched, solo), 1).cpu().numpy()
            else:
                ans = batched.cpu().numpy()
        assert np.isfinite(ans).all()
        return ans

    def check(self):
        x = np.random.default_rng(874).normal(0, 0.1, (32, 12, 2500)).astype("float32")
        u = self.run(x)
        prior = self.use
        self.use = False
        v = self.run(x)
        self.use = prior
        assert np.max(abs(u - v)) < 1e-6
        audit(("Graph validation", np.max(abs(u - v)), np.max(abs(v[:, 1] - v[:, 0]))))


def score(net, t):
    tag = "pred77_" + t
    if (F / (tag + ".npy")).exists():
        return
    x = pub(t)
    one = pub(t, "single")
    ix = memmap(t + "_order")
    n = len(x)
    assert len(ix) == len(one) == n
    assert np.array_equal(np.sort(ix), np.arange(n))
    cfg = config("ref_" + t)
    params = config("batch_" + t + "10000")
    ufile = F / (tag + ".partial")
    state = F / (tag + ".step")
    start = int(state.read_text()) if state.exists() and ufile.exists() else 0
    A = np.lib.format.open_memmap(
        ufile, mode="r+" if start else "w+", dtype="float32", shape=(n, 4, 77)
    )
    err = 0.0
    numerics = 0.0
    s = 0
    for bulk in params:
        end = s + bulk["n"]
        for i in range(s, end, 32):
            e = min(end, i + 32)
            if e <= start:
                continue
            v = x[i:e]
            orig = locked(v, bulk)
            A[i:e, 0] = net.run(orig, False)
            oscores = net.run(one[i:e].copy())
            numerics = max(numerics, float(np.max(abs(oscores[:, 0] - oscores[:, 1]))))
            A[i:e, 1] = oscores[:, 1]
            A[i:e, 2:] = pair(v, cfg, net)
            if i == s or i % 4096 == 0:
                with net.t.inference_mode():
                    expected = net.direct(net.t.from_numpy(orig).to("cuda")).cpu().numpy()
                err = max(err, float(abs(expected - A[i:e, 0]).max()))
            if (i - s) % 1024 == 0 or e == end:
                A.flush()
                state.write_text(str(e))
                audit(("77", t, e, n))
        s = end
    assert s == n and np.isfinite(A).all() and np.min(A) >= 0 and np.max(A) <= 1
    assert err < 1e-6 and numerics < 1e-4
    logjson(
        tag,
        dict(
            n=n,
            orig_direct=err,
            single_numeric=numerics,
            fixed_numeric=float(abs(A[:, 2] - A[:, 3]).max()),
            resume=start,
        ),
    )
    keep(tag, A[np.argsort(ix)])
    del A
    ufile.unlink()
    audit(("complete", t))


if __name__ == "__main__":
    net = Multi()
    for name in names[1:]:
        score(net, name)
''',
    'diagnoses/transfer.py': r'''"""Additional controls. Frozen reference, independent evaluation cases and paired resampling."""

from local_cache import (
    F,
    arr,
    audit,
    estimate,
    logjson,
    memmap,
    names,
    np,
    read,
    results,
    sys,
    time,
)
from stats_inference import binary, delong, C, tango, SEED, B
from performance import calibration, withfix, measure
from scipy.special import expit, logit
from scipy.stats import kendalltau


def raw():
    h = memmap("mimic_hold")
    y = memmap("y")
    ix = np.ones(len(y), bool)
    ix[h] = False
    r = np.flatnonzero(ix & (y >= 0))
    valid = y[h] >= 0
    hh = h[valid]
    assert len(r) == 2424 and len(hh) == 21910 and y[r].sum() == 455 and y[hh].sum() == 4189
    orig = memmap("mimic_orig").astype(float)
    scores = np.column_stack([orig[h, 0]] + [memmap("mimic_" + t) for t in names[1:]])
    q = np.stack([orig[r, 0], *arr("controls")[r, 12::3].astype(float).T], 1)
    return h, hh, y[hh], r, y[r], orig, valid, scores[valid], q


def shifts(p, y, pt, yt, reps=B):
    n = len(y)
    nt = len(yt)
    assert p.shape == (n, 4) and pt.shape == (nt, 4)
    assert np.all((pt > 0) & (pt < 1))
    OT = (pt / (1 - pt)).T.copy()
    sidx = [np.argsort(v, kind="stable") for v in p.T]
    order = []
    for v in pt.T[1:]:
        j = np.flatnonzero(yt == 0)
        order.append(j[np.argsort(v[j], kind="stable")])
    fp = ((pt[:, 0] >= C) & (yt == 0)).astype(float)
    sy = y.sum()

    def cut(w):
        target = w @ yt
        # Bernoulli calibration with intercept only, solved on the reference sample.
        off = np.zeros(4)
        for _ in range(12):
            odds = OT * np.exp(off)[:, None]
            prob = odds / (1 + odds)
            delta = (target - prob @ w) / ((prob * (1 - prob)) @ w)
            off += delta
            if np.max(abs(delta)) < 1e-9:
                break
        assert np.max(abs(delta)) < 1e-8
        target = int((1 - yt) @ w - fp @ w)
        thresholds = []
        for j, a in enumerate(order):
            u = np.cumsum(w[a])
            q, r = np.searchsorted(u, [target, target + 1])
            thresholds.append((pt[a[q], j + 1] + pt[a[r], j + 1]) * 0.5)
        return np.column_stack(
            [expit(logit(C) - off[1:]), expit(logit(C) - off[1:] + off[0]), thresholds]
        ), off

    def rates(w, T):
        pos = w @ y
        neg = w.sum() - pos

        def fn(j, t):
            ix = sidx[j]
            k = np.searchsorted(p[ix, j], t, side="left")
            tp = np.cumsum(w[ix] * y[ix])
            tn = np.cumsum(w[ix] * (1 - y[ix]))
            fn = np.r_[0, tp][k]
            fp = neg - np.r_[0, tn][k]
            return np.stack(
                [t, 100 * (1 - fn / pos), 100 * (1 - fp / neg), 100 * (fn + fp) / (pos + neg)], -1
            )

        base = fn(0, np.array([C]))[0]
        base[0] = 0
        return np.stack([fn(j + 1, t) for j, t in enumerate(T)]) - base

    tt, off = cut(np.ones(nt))
    assert np.max(abs(off - np.array([calibration(q, yt)[2] for q in pt.T]))) < 1e-7
    point = rates(np.ones(n), tt)
    for i in range(3):
        for j in range(3):
            a = p[:, i + 1] >= tt[i, j]
            b = p[:, 0] >= C
            vals = [
                (a[y == 1].mean() - b[y == 1].mean()),
                (b[y == 0].mean() - a[y == 0].mean()),
                np.mean(a != y) - np.mean(b != y),
            ]
            assert np.max(abs(np.array(vals) * 100 - point[i, j, 1:])) < 1e-9
    rng = np.random.default_rng(503001)
    sim = []
    for i in range(reps):
        wt = np.bincount(rng.integers(nt, size=nt), minlength=nt).astype(float)
        w = np.bincount(rng.integers(n, size=n), minlength=n).astype(float)
        sim.append(rates(w, cut(wt)[0]))
        if (i + 1) % 1000 == 0:
            audit(("refit", i + 1))
    return off, np.stack((point, *np.percentile(sim, [2.5, 97.5], axis=0)), axis=-1)


def transfer():
    h, hh, y, r, yt, orig, valid, p, pt = raw()
    off, ci = shifts(p, y, pt, yt)
    q = arr("controls").astype(float)
    full = memmap("mimic_local")[hh, 1]
    local = np.array([estimate(full, y)(np.ones(len(y)))])
    vals = []
    for j in range(3):
        u = p[:, j + 1]
        bounds = delong(y, p[:, 0], u)[0]
        odds = logit(u) - logit(p[:, 0])
        rnk = kendalltau(p[:, 0], u).statistic
        components = [full, q[hh, 10 + j * 3], q[hh, 11 + j * 3], u]
        z = np.array([estimate(v, y)(np.ones(len(y))) for v in components])
        assert np.allclose(local, z[:1])
        a, b, c, d0 = z
        sc = 0.5 * ((b - a) + (d0 - c))
        fl = 0.5 * ((c - a) + (d0 - b))
        assert np.allclose(sc + fl, d0 - a)
        vals.append(
            dict(
                delong=bounds,
                offset=np.percentile(odds, [5, 50, 95]),
                sd=odds.std(),
                tau=rnk,
                metrics=z,
                scale=sc,
                bands=fl,
            )
        )
    logjson("shifts", dict(offs=off, ci=ci, details=vals, means=p.mean(0)))
    audit("Refit and attribution complete")


def paths():
    h, hh, y, r, yt, orig, valid, p, pt = raw()
    k, rows, z, labels = read()
    assert np.array_equal([int(i[0]) for i in k], memmap("mimic_id"))
    assert np.array_equal(labels, memmap("y"))
    withfix(z, results("ablate", k))
    for j, t in enumerate(["sl", "small", "single"]):
        np.testing.assert_array_equal(orig[:, j], z[t])
    a = arr("controls")[h, :10].astype(float).reshape(len(h), 5, 2)
    frozen = np.asarray(memmap("mimic_local")[h]).astype(float)
    np.testing.assert_array_equal(frozen[:, 1], z["locked_single"][h])
    orig0 = orig[h, 0]
    solo = arr("single_record").astype(float)
    arm = [
        np.column_stack([orig0, orig[h, 2]]),
        *np.moveaxis(a, 1, 0),
        np.column_stack([z["ref_batch"][h], z["ref_single"][h]]),
        frozen,
        np.column_stack([orig0, solo[:, 1]]),
        solo,
    ]
    return y, valid, orig0, np.array(arm)


def ablate(reps=B):
    y, valid, orig, arms = paths()
    p = np.stack([orig[valid]] + [a[valid, 1] for a in arms[:-1]])
    assert np.all(np.isfinite(p)) and (p >= 0).all() and (p <= 1).all()
    stats = [estimate(v, y) for v in p]

    def fn(w):
        return np.array([f(w) for f in stats])

    m = fn(np.ones(len(y)))
    rng = np.random.default_rng(SEED)
    samples = np.empty((reps, *m.shape))
    for j in range(reps):
        w = np.bincount(rng.integers(len(y), size=len(y)), minlength=len(y)).astype(float)
        samples[j] = fn(w)
        if (j + 1) % 1000 == 0:
            audit(("engineering bootstrap", j + 1))

    def contrast(k):
        diff = samples - samples[:, k : k + 1]
        ci = np.stack((m - m[k], *np.percentile(diff, [2.5, 97.5], axis=0)), axis=-1)
        for i, u in enumerate(p):
            ci[i, 0] = delong(y, p[k], u)[0]
            for j, t in enumerate(["sens", "spec"]):
                if k != i:
                    ci[i, j + 3] = binary(y, p[k], u, t)[3] * 100
        return ci

    np.savez(
        F / "ablation.npz",
        arms=arms,
        valid=valid,
        orig=orig,
        y=y,
        point=m,
        ci=contrast(0),
        vsfix=contrast(8),
    )
    audit("Engineering summary complete")


if __name__ == "__main__":
    if "--wait" in sys.argv:
        while not (F / "controls.npy").exists():
            time.sleep(20)
    if not (F / "shifts.json").exists():
        transfer()
    if "--wait" in sys.argv:
        while not (F / "single_record.npy").exists():
            time.sleep(20)
    ablate()
''',
    'repositories/verify_sources.py': r'''"""Check frozen public files, code ranges and source metadata."""

import argparse
import concurrent.futures as cf
import hashlib
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent

data = json.loads((HERE / "versions.json").read_text("utf8"))
git = {r["k"]: r for r in data["git"]}
hf = {v["key"]: v for v in data["hf"]}
if not __debug__:
    raise RuntimeError("Enable Python assertions")
assert len(git) == 20 and len(hf) == 9
for h in hf.values():
    assert h["sha"] == h["revision"] and re.fullmatch("[a-f0-9]{40}", h["sha"])
    assert h["gated"] is False


def jobs():
    rows = data["evidence"]
    assert len(rows) == 74 and sum(len(t[-1]) for t in rows) == 132
    lookup = {(tag, path): digest for tag, path, digest, spans in rows}
    for tag, path, digest, spans in rows:
        assert re.fullmatch("[0-9a-f]{64}", digest)
        assert tag in git or tag in ("cvd", "candidate")
        assert all(1 <= i <= j for i, j in spans)
    for path in ("clsa_cvd/model.py", "clsa_cvd/preprocessing.py", "clsa_cvd/artifacts.json"):
        assert lookup["hw", path] == lookup["cvd", path]
    return rows


def utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def pull(url):
    assert url.startswith(
        ("https://github.com/", "https://raw.githubusercontent.com/", "https://huggingface.co/")
    )
    for delay in [1, 3, 0]:
        try:
            with urlopen(
                Request(url, headers={"User-Agent": "ECG-public-source-verifier"}), timeout=50
            ) as f:
                return f.read()
        except OSError:
            if delay == 0:
                raise
            time.sleep(delay)


def giturl(k):
    return "https://github.com/" + git[k]["repository"]


def hfurl(k):
    return "https://huggingface.co/" + hf[k]["id"]


def srcurl(tag):
    if tag == "candidate":
        r = data["pull_request_88"]
        return "https://raw.githubusercontent.com/" + r["repository"] + "/" + r["commit"] + "/"
    if tag == "cvd":
        return hfurl(tag) + "/raw/" + hf[tag]["revision"] + "/"
    return (
        "https://raw.githubusercontent.com/"
        + git[tag]["repository"]
        + "/"
        + git[tag]["commit"]
        + "/"
    )


def check_date(tag):
    r = git[tag]
    page = pull(giturl(tag) + "/commit/" + r["commit"]).decode("utf8")
    dates = re.findall(r'"committedDate"\s*:\s*"([^"]+)"', page)
    if dates and utc(dates[0]) == utc(r["date"]):
        return
    raise ValueError("Commit date unavailable or changed: " + tag)


def check_live(tag):
    r = git[tag]
    u = giturl(tag)
    cmd = [
        "git",
        "-c",
        "credential.interactive=false",
        "ls-remote",
        "--symref",
        u + ".git",
        "HEAD",
        "refs/tags/*",
    ]
    for attempt in range(5):
        try:
            txt = subprocess.check_output(
                cmd, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, text=True, timeout=60
            )
            break
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))
    head = next(
        v.split()[0]
        for v in txt.splitlines()
        if not v.startswith("ref:") and v.split()[1] == "HEAD"
    )
    refs = {a.split()[1][10:]: a.split()[0] for a in txt.splitlines() if "refs/tags/" in a}
    atom = ET.fromstring(pull(u + "/releases.atom"))
    rel = atom.find("{*}entry")
    if rel is not None:
        entry = rel.find("{*}link").get("href")
        updated = rel.find("{*}updated").text
        name = entry.split("/releases/tag/")[-1]
        pointed = refs.get(name + "^{}", refs.get(name, "?"))
    else:
        entry = updated = pointed = "–"
    expected = r["releases"][0] if r["releases"] else dict(url="–", update="–")
    print(tag, "HEAD", head, "release", entry, updated, "tag target", pointed, flush=True)
    return tag, head == r["commit"] and entry == expected["url"] and updated == expected[
        "update"
    ] and (tag != "hw" or pointed == head)


def check_hf(k):
    v = hf[k]
    doc = json.loads(pull("https://huggingface.co/api/models/" + v["id"] + "?blobs=true"))
    files = {
        s["rfilename"]: dict(size=s["size"], sha256=s["lfs"]["sha256"])
        for s in doc.get("siblings", [])
        if "lfs" in s and "/" not in s["rfilename"]
    }
    assert doc["id"].lower() == v["id"].lower()
    print(k, "HF", doc["sha"], doc.get("gated"))
    return k, doc["sha"] == v["revision"] and doc["gated"] == v["gated"] and (
        k == "cvd" or files == v["files"]
    )


def check_source(job):
    tag, path, digest, spans = job
    assert ".." not in Path(path).parts
    b = pull(srcurl(tag) + quote(path, safe="/"))
    assert hashlib.sha256(b).hexdigest() == digest, (tag, path)
    assert all(1 <= i <= j <= len(b.splitlines()) for i, j in spans), (tag, path)
    if tag == "hw" and path == "models/manifest.json":
        m = json.loads(b)["models"]
        for key, row in hf.items():
            if key != "cvd":
                assert (
                    m[key]["revision"] == row["sha"]
                    and m[key]["repository"].lower() == row["id"].lower()
                )
    if tag == "hw" and path == "README.md":
        assert b"legacy batch spectral scaling and filtering" in b
    if tag == "cvd" and path == "README.md":
        assert b"DeepECG-SSL v2 (amplitude-preserved)" in b


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--online", action="store_true")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()

    evidence = jobs()
    print(
        len(git),
        "repositories",
        len(evidence),
        "files",
        sum(len(r[-1]) for r in evidence),
        "intervals",
    )
    if args.online:
        with cf.ThreadPoolExecutor(3) as pool:
            list(pool.map(check_source, evidence))
            list(pool.map(check_date, git))
        print("Checked all source digests, line intervals and UTC commit dates.")
    if args.live:
        with cf.ThreadPoolExecutor(3) as pool:
            status = list(pool.map(check_live, git)) + list(pool.map(check_hf, hf))
        diff = [k for k, ok in status if not ok]
        if diff:
            raise ValueError("Changed upstream metadata: " + str(diff))
        print("Current remote heads and release metadata match the snapshot.")


if __name__ == "__main__":
    main()
''',
    'repositories/versions.json': r'''{
  "git": [
    {
      "k": "hw",
      "repository": "HeartWise-AI/DeepECG_Docker",
      "commit": "59ebac74eb13096e711fe7605658b7b7d66cf7b0",
      "branch": "main",
      "date": "2026-12-13T17:13:25-08:00",
      "releases": [
        {
          "update": "2026-12-23T16:48:38Z",
          "url": "https://github.com/HeartWise-AI/DeepECG_Docker/releases/tag/v1.2.0"
        },
        {
          "update": "2026-03-13T13:53:48Z",
          "url": "https://github.com/HeartWise-AI/DeepECG_Docker/releases/tag/v1.1.0"
        },
        {
          "update": "2025-04-08T19:26:28Z",
          "url": "https://github.com/HeartWise-AI/DeepECG_Docker/releases/tag/deepecg"
        }
      ]
    },
    {
      "k": "mini",
      "repository": "PierreElias/IntroECG",
      "commit": "15233e9392e9dc10c136a5624abf10199207bce9",
      "branch": "master",
      "date": "2026-04-20T14:03:50-07:00",
      "releases": []
    },
    {
      "k": "founder",
      "repository": "PKUDigitalHealth/ECGFounder",
      "commit": "04edac702b61c91face519774ddcc0cd712fef23",
      "branch": "master",
      "date": "2026-02-05T22:45:00+08:00",
      "releases": []
    },
    {
      "k": "mhi",
      "repository": "HeartWise-AI/ecg-ai-af-mhi",
      "commit": "064a819e17075d77d6ad2d66e3ae2660200a3031",
      "branch": "main",
      "date": "2026-12-11T13:34:41-05:00",
      "releases": []
    },
    {
      "k": "proph",
      "repository": "dr-you-group/PROPHECG-Age",
      "commit": "e2761cd2bec720776a4be7384a4e3109d0d91ab2",
      "branch": "main",
      "date": "2024-10-06T07:24:21Z",
      "releases": []
    },
    {
      "k": "ath",
      "repository": "AIBAT-LMU/ecg-fm-athletes",
      "commit": "3c04f334dd084efc38322c7abf19e039269f914e",
      "branch": "main",
      "author_date": "Tue, 24 Nov 2026 08:49:40 +0100",
      "date": "2026-11-24T08:49:40+01:00",
      "releases": [
        {
          "update": "2026-11-23T18:58:39Z",
          "url": "https://github.com/AIBAT-LMU/ecg-fm-athletes/releases/tag/v1.0.0"
        }
      ]
    },
    {
      "k": "scripps",
      "repository": "scripps-research/ecg_reconstruction",
      "commit": "00e83949d32bd41808e9d787abc9a3187265c1de",
      "branch": "main",
      "date": "2024-07-23T11:47:33+02:00",
      "releases": []
    },
    {
      "k": "phewas",
      "repository": "broadinstitute/ml4h",
      "commit": "2a817e7b1679c5eda25523f84bfab6a6c3451b6c",
      "branch": "master",
      "date": "2026-12-02T20:02:05-05:00",
      "releases": [
        {
          "update": "2026-09-28T15:40:30Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.1.4"
        },
        {
          "update": "2026-05-15T15:40:47Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.1.3"
        },
        {
          "update": "2026-01-28T20:46:45Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.1.2"
        },
        {
          "update": "2025-09-11T17:44:44Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.1.1"
        },
        {
          "update": "2025-05-05T16:25:12Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.1.0"
        },
        {
          "update": "2025-05-02T01:14:56Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.0.21"
        },
        {
          "update": "2025-05-02T16:01:38Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.0.21d"
        },
        {
          "update": "2025-05-02T15:54:24Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.0.21c"
        },
        {
          "update": "2025-05-02T14:34:13Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.0.21b"
        },
        {
          "update": "2025-05-02T14:17:47Z",
          "url": "https://github.com/broadinstitute/ml4h/releases/tag/v0.0.21a"
        }
      ]
    },
    {
      "k": "surv",
      "repository": "Imshepherd/ECGSurvNet",
      "commit": "68e3b7c58491a38d731d43626f98443e53d035a5",
      "branch": "main",
      "date": "2022-01-21T19:13:28+08:00",
      "releases": [
        {
          "update": "2024-03-31T11:01:19Z",
          "url": "https://github.com/Imshepherd/ECGSurvNet/releases/tag/v1.0.1"
        },
        {
          "update": "2022-01-21T11:13:28Z",
          "url": "https://github.com/Imshepherd/ECGSurvNet/releases/tag/v1.0"
        }
      ]
    },
    {
      "k": "clip",
      "repository": "scripps-research-querlab/ecg_clip",
      "commit": "110d1ef7b13f777428b608bd89a4c847f6263afb",
      "branch": "main",
      "author_date": "Wed, 19 Aug 2026 17:30:58 +0200",
      "date": "2026-08-19T17:30:58+02:00",
      "releases": []
    },
    {
      "k": "home",
      "repository": "xup6fup/HOME",
      "commit": "84342b0aafe9b10bdad4f348dd8c316e7a59be59",
      "branch": "main",
      "date": "2026-07-07T06:49:33+08:00",
      "releases": [
        {
          "update": "2025-12-22T06:53:25Z",
          "url": "https://github.com/xup6fup/HOME/releases/tag/v1.0.0"
        }
      ]
    },
    {
      "k": "aflong",
      "repository": "tyoung089/AFib_long_share",
      "commit": "b72922f5f8d4f045b7a7bd02dd5aa0ed65ea78d5",
      "branch": "main",
      "author_date": "Fri, 27 Nov 2026 19:23:06 +0000",
      "date": "2026-11-27T19:23:06Z",
      "releases": [
        {
          "update": "2026-11-27T19:23:38Z",
          "url": "https://github.com/tyoung089/AFib_long_share/releases/tag/v1.0.0"
        }
      ]
    },
    {
      "k": "aml",
      "repository": "khhungg/AI-ECG-transformer-model",
      "commit": "fb9038f96b3a0c37bf308988a2722ccc3022e553",
      "branch": "main",
      "author_date": "Fri, 24 Apr 2026 18:13:23 +0000",
      "date": "2026-04-24T18:13:23Z",
      "releases": []
    },
    {
      "k": "fm",
      "repository": "bowang-lab/ecg-fm",
      "commit": "9f926f1911bb9f24789b5c6407677d58ad753054",
      "branch": "main",
      "date": "2026-01-14T18:25:07-05:00",
      "releases": []
    },
    {
      "k": "hubert",
      "repository": "Edoar-do/HuBERT-ECG",
      "commit": "1d7a7db2706ce446616890b9c3445f3fcd45e351",
      "branch": "master",
      "date": "2026-12-09T12:07:34Z",
      "releases": [
        {
          "update": "2026-10-04T15:24:49Z",
          "url": "https://github.com/Edoar-do/HuBERT-ECG/releases/tag/v4.0"
        }
      ]
    },
    {
      "k": "lfm",
      "repository": "biomed-AI/ECG-LFM",
      "commit": "647369a012dd8d5d362e99e2bf238c91f3e1d03b",
      "branch": "master",
      "date": "2026-05-26T15:57:29+08:00",
      "releases": []
    },
    {
      "k": "ribeiro",
      "repository": "antonior92/automatic-ecg-diagnosis",
      "commit": "403934867cea25a85b54faca025ac65b1ac18a45",
      "branch": "master",
      "date": "2022-02-22T15:31:19+01:00",
      "releases": []
    },
    {
      "k": "age",
      "repository": "antonior92/ecg-age-prediction",
      "commit": "f192e49e095708c038e4f430a41ad31fc4d3f8bd",
      "branch": "main",
      "date": "2023-09-05T10:01:29+02:00",
      "releases": [
        {
          "update": "2021-06-17T17:20:07Z",
          "url": "https://github.com/antonior92/ecg-age-prediction/releases/tag/v1.0"
        }
      ]
    },
    {
      "k": "ptb",
      "repository": "helme/ecg_ptbxl_benchmarking",
      "commit": "cdbf4e66d7e57d9b6a2657b6024716212b8d0afa",
      "branch": "master",
      "date": "2025-06-04T16:24:53+02:00",
      "releases": []
    },
    {
      "k": "lc",
      "repository": "HAIRLAB/ECG",
      "commit": "72dc49af70b328159c3e28f05a42fb2d3af7c1eb",
      "branch": "master",
      "author_date": "Fri, 19 Jun 2020 22:16:08 +0800",
      "date": "2020-06-19T22:16:08+08:00",
      "releases": []
    }
  ],
  "hf": [
    {
      "id": "heartwise/EfficientNetV2_77_Classes",
      "key": "efficientnetv2_77_classes",
      "revision": "82274f2e6da2414ab37f209fd9bbb8d480f9543a",
      "sha": "82274f2e6da2414ab37f209fd9bbb8d480f9543a",
      "lastModified": "2025-01-22T20:16:06.000Z",
      "gated": false,
      "files": {
        "efficientnet_deepecg_unscaled.pt": {
          "size": 7192157,
          "sha256": "247fa9b57dfc1f8ea2c968302a8e88cf6bbe0ba48f61a75468b8fa47d19568a4"
        }
      },
      "utc": "2026-12-30T11:56:31+00:00"
    },
    {
      "id": "heartwise/EfficientNetV2_AFIB_5y",
      "key": "efficientnetv2_afib_5y",
      "revision": "0c410e854b60335c09c7e8ba13eb583311dd9600",
      "sha": "0c410e854b60335c09c7e8ba13eb583311dd9600",
      "lastModified": "2025-01-22T20:17:14.000Z",
      "gated": false,
      "files": {
        "afib_5y.pt": {
          "size": 7149437,
          "sha256": "f5dabb07ba82f982cdf18a068838400788eeafa30c48b0d4d0ab83c5bac862b1"
        }
      },
      "utc": "2026-12-30T11:56:30+00:00"
    },
    {
      "id": "heartwise/EfficientNetV2_LVEF_equal_under_40",
      "key": "efficientnetv2_lvef_equal_under_40",
      "revision": "973b356566b0397283fe5741b70342d1275d6016",
      "sha": "973b356566b0397283fe5741b70342d1275d6016",
      "lastModified": "2025-01-22T20:16:32.000Z",
      "gated": false,
      "files": {
        "lvef_under_equal_40.pt": {
          "size": 7154109,
          "sha256": "605cabad817067c225602e70158b15a65a5bfdd8fc94fdec1f54fc3c228541e8"
        }
      },
      "utc": "2026-12-30T11:56:31+00:00"
    },
    {
      "id": "heartwise/EfficientNetV2_LVEF_under_50",
      "key": "efficientnetv2_lvef_under_50",
      "revision": "f3d8d94e703c0172be43f1267611d14a36b464eb",
      "sha": "f3d8d94e703c0172be43f1267611d14a36b464eb",
      "lastModified": "2025-01-22T20:16:57.000Z",
      "gated": false,
      "files": {
        "lvef_under_50.pt": {
          "size": 7163657,
          "sha256": "01cf98fe6afc3bf70cf1c57f30ceaa673c6154506c22f2019976722b129d7d95"
        }
      },
      "utc": "2026-12-30T11:56:31+00:00"
    },
    {
      "id": "heartwise/WCR_77_Classes",
      "key": "wcr_77_classes",
      "revision": "1a29567e09e8ba38c6ad830e94b8e01f1057989f",
      "sha": "1a29567e09e8ba38c6ad830e94b8e01f1057989f",
      "lastModified": "2024-11-02T16:14:16.000Z",
      "gated": false,
      "files": {
        "base_ssl.pt": {
          "size": 1090680436,
          "sha256": "39985e904bfcc4e3fa58f3e631d84598c7228bfa821a3279109dc2e05f54383c"
        },
        "wcr_77_classes.pt": {
          "size": 1085275502,
          "sha256": "e96da3efb61270e2387edb7edb9a291a75f17427e70af8ffb808ae60295fd332"
        }
      },
      "utc": "2026-12-30T11:56:31+00:00"
    },
    {
      "id": "heartwise/WCR_AFIB_5Y",
      "key": "wcr_afib_5y",
      "revision": "c3051308bded0d94cd76b0e34c39f3dc8d63882a",
      "sha": "c3051308bded0d94cd76b0e34c39f3dc8d63882a",
      "lastModified": "2024-11-02T16:17:06.000Z",
      "gated": false,
      "files": {
        "base_ssl.pt": {
          "size": 1090680436,
          "sha256": "39985e904bfcc4e3fa58f3e631d84598c7228bfa821a3279109dc2e05f54383c"
        },
        "wcr_afib_5y.pt": {
          "size": 1085314304,
          "sha256": "e24eb62810a9b608ec855454d6651939556141be7777722a2a55f73eb7506e9e"
        }
      },
      "utc": "2026-12-30T11:56:32+00:00"
    },
    {
      "id": "heartwise/WCR_LVEF_equal_under_40",
      "key": "wcr_lvef_equal_under_40",
      "revision": "ebd9ecc4400504088831e5263747ab2cc355b924",
      "sha": "ebd9ecc4400504088831e5263747ab2cc355b924",
      "lastModified": "2024-11-02T16:15:05.000Z",
      "gated": false,
      "files": {
        "base_ssl.pt": {
          "size": 1090680436,
          "sha256": "39985e904bfcc4e3fa58f3e631d84598c7228bfa821a3279109dc2e05f54383c"
        },
        "wcr_lvef_equal_under_40.pt": {
          "size": 1084575080,
          "sha256": "96e561be1ef2aee5595766e8028df9a7cb2fa6fc5e33d770b1b7454a2e30f9c1"
        }
      },
      "utc": "2026-12-30T11:56:32+00:00"
    },
    {
      "id": "heartwise/WCR_LVEF_under_50",
      "key": "wcr_lvef_under_50",
      "revision": "f279a3692c575cb13b35d03024557975fe6da7cf",
      "sha": "f279a3692c575cb13b35d03024557975fe6da7cf",
      "lastModified": "2024-11-02T16:15:56.000Z",
      "gated": false,
      "files": {
        "base_ssl.pt": {
          "size": 1090680436,
          "sha256": "39985e904bfcc4e3fa58f3e631d84598c7228bfa821a3279109dc2e05f54383c"
        },
        "wcr_lvef_under_50.pt": {
          "size": 1084575080,
          "sha256": "2c23f22dcbd3733b77d657005032ad1f8e06c4fa17aadf455ba157a1f8bdad52"
        }
      },
      "utc": "2026-12-30T11:56:32+00:00"
    },
    {
      "id": "heartwise/DeepECG-SSL-CLSA-CVD",
      "key": "cvd",
      "revision": "12be54ecabbb12b08c280c58c51688974ec12985",
      "sha": "12be54ecabbb12b08c280c58c51688974ec12985",
      "lastModified": "2026-10-23T22:59:57.000Z",
      "gated": false,
      "files": {},
      "utc": "2026-12-30T11:56:32+00:00"
    }
  ],
  "evidence": [
    [
      "hw",
      "utils/constants.py",
      "5143270f19882d4bcccc6d948df75176f2b4e55a9ea94fc6e53c1693b5f579ad",
      [
        [
          72,
          89
        ],
        [
          201,
          278
        ],
        [
          573,
          573
        ],
        [
          72,
          89
        ],
        [
          569,
          573
        ],
        [
          539,
          572
        ]
      ]
    ],
    [
      "hw",
      "utils/analysis_pipeline.py",
      "5b5453846e18731b09c3c2e9c5e152ac815d92b7b83d2ef2d215a53b8ba4560e",
      [
        [
          252,
          292
        ],
        [
          315,
          321
        ],
        [
          281,
          293
        ],
        [
          314,
          322
        ],
        [
          257,
          274
        ],
        [
          516,
          527
        ],
        [
          468,
          490
        ],
        [
          358,
          372
        ],
        [
          251,
          252
        ]
      ]
    ],
    [
      "hw",
      "utils/ecg_signal_processor.py",
      "66413251354a78ab84edbb94c847c01db92c5a764a65e2a3077e24f0951d01fb",
      [
        [
          29,
          64
        ],
        [
          135,
          165
        ],
        [
          204,
          224
        ],
        [
          253,
          281
        ],
        [
          29,
          63
        ],
        [
          253,
          281
        ]
      ]
    ],
    [
      "hw",
      "models/efficientnet_wrapper.py",
      "ccf11172f68951ce51b73f0a8a9a7e18c9e535cd6797af10e1dfca92de57efff",
      [
        [
          39,
          43
        ],
        [
          31,
          43
        ]
      ]
    ],
    [
      "hw",
      "models/wcr_ecg_transformer.py",
      "4d5af2c00da46ad7e543c1b92c65c620febeb8a3821071d91c2646dd5afad97e",
      [
        [
          53,
          63
        ],
        [
          49,
          63
        ]
      ]
    ],
    [
      "hw",
      "README.md",
      "b45f9ccc85e0d72d6f8de33ec9f3f56a91152090baa05460bcfc3a5ccd084e09",
      [
        [
          331,
          339
        ],
        [
          999,
          1003
        ],
        [
          999,
          1003
        ],
        [
          638,
          643
        ],
        [
          67,
          70
        ],
        [
          771,
          774
        ],
        [
          151,
          160
        ],
        [
          616,
          625
        ],
        [
          331,
          339
        ]
      ]
    ],
    [
      "hw",
      "thresholds/77_tasks_final.json",
      "5be7f7a15dddd2e516033807ae4a594c25e344d6139a7981d01e954e1c7e244a",
      [
        [
          22,
          25
        ],
        [
          62,
          97
        ],
        [
          166,
          169
        ]
      ]
    ],
    [
      "mini",
      "7-EchoNext Minimodel/preprocess.py",
      "35a2644e60dec56f482081c7d3292709d7d4ba98203bee7e687f1f6622330d63",
      [
        [
          42,
          52
        ],
        [
          89,
          114
        ]
      ]
    ],
    [
      "mini",
      "7-EchoNext Minimodel/cradlenet/scripts/inference/base.py",
      "e1a8b603be4207edd8fb826094587dc0a979e4c3db691b2fcb52bf647b1d27be",
      [
        [
          27,
          43
        ]
      ]
    ],
    [
      "founder",
      "ptbxl_eval.py",
      "c16759b2477ae9fcdd24b9190411796bc7656a562cec750b229677c14812a176",
      [
        [
          35,
          36
        ],
        [
          63,
          78
        ],
        [
          120,
          129
        ]
      ]
    ],
    [
      "founder",
      "net1d.py",
      "832bf90e05e20e62db6f9c7007acf7f0b1f739938ab80fa9b2c1ad438e8da7f7",
      [
        [
          134,
          156
        ]
      ]
    ],
    [
      "mhi",
      "predict.py",
      "43e00a0a2ca17663accefa819b54de14098c0b0bc2dbea6566c109f359796354",
      [
        [
          76,
          109
        ]
      ]
    ],
    [
      "mhi",
      "ECGDataset.py",
      "0f1d52a0f9584ac1a78a7b6b8fabaffc84f263670f8a52b47d1289675687a2a0",
      [
        [
          84,
          92
        ]
      ]
    ],
    [
      "mhi",
      "utils_mimic_dataset/extract-mimic-data/scale_mimic_waveforms.py",
      "e525b7ac51c4a26660d821460acf0ea74f43736c00ff63726e799aa6038b8be2",
      [
        [
          95,
          105
        ]
      ]
    ],
    [
      "proph",
      "evaluate.py",
      "e1f19d9c942c2e09a9b52559501d30ae39027f15516fabdc1f40e8c78ff3c841",
      [
        [
          33,
          43
        ],
        [
          56,
          73
        ]
      ]
    ],
    [
      "proph",
      "resnet.py",
      "4bc6e02243eb655b4b62b7afa4307ea504d72de89862367ff913770ea4a66e06",
      [
        [
          33,
          39
        ]
      ]
    ],
    [
      "ath",
      "src/ecgath/preprocessing/signals.py",
      "e9c6efb6eb083ea3a761e615941522201f1fe336e3fa5701e5edf3943296de35",
      [
        [
          243,
          264
        ],
        [
          355,
          369
        ]
      ]
    ],
    [
      "ath",
      "scripts/03_evaluate.py",
      "7de9277185e01b2d0269dddd0ed40b810d190a60632432239f97330994cc172a",
      [
        [
          124,
          135
        ]
      ]
    ],
    [
      "scripps",
      "util_functions/general.py",
      "90d7b23561d1b0adadf0831a2bdb71abcd5ceadd696b485f2e46c1cb320f4109",
      [
        [
          119,
          125
        ]
      ]
    ],
    [
      "scripps",
      "load_functions/load_leads.py",
      "89e268b9e57eca53312619f42593c242fe3461abc1b98b25deb42d12decbb639",
      [
        [
          178,
          187
        ]
      ]
    ],
    [
      "scripps",
      "learn_functions/convolutional_block.py",
      "fc409379396d9b66a993872af062781cb197fe2419f3c2047533234c990ec32d",
      [
        [
          168,
          194
        ]
      ]
    ],
    [
      "scripps",
      "training_functions/single_reconstruction_manager.py",
      "777dd8b54edf3fed7dcdf45f968af051acc0de7b7f251fa3e68c4da44c78a76e",
      [
        [
          296,
          318
        ]
      ]
    ],
    [
      "phewas",
      "model_zoo/ECG_PheWAS/ecg_median_autoencoder_latent_space_infer.ipynb",
      "fac9d3defe76c5f1d794f4151fe1fc873e9717f1a99e424c075917e9eb10f233",
      [
        [
          101,
          123
        ],
        [
          138,
          159
        ],
        [
          973,
          983
        ]
      ]
    ],
    [
      "phewas",
      "model_zoo/ECG2AF/ecg2af_infer.ipynb",
      "946d6c31bc79168016a2f1d05c800f4ac55ab93e96d5a6c829c2c2da639c74d4",
      [
        [
          24,
          45
        ]
      ]
    ],
    [
      "surv",
      "code/1. processing data/2. pre-processing data.R",
      "7c88efff9cca8b8c819daafdbe1dc40e33ddf0be4d98cdfe0f26076bdaf443a1",
      [
        [
          30,
          55
        ],
        [
          81,
          87
        ]
      ]
    ],
    [
      "surv",
      "code/3. evaluation/evaluation_ECGSurvNet.R",
      "2ad75b263454b3b852a7b28680770db6284bc5e1adc27cecb3403a057cd254f2",
      [
        [
          10,
          25
        ]
      ]
    ],
    [
      "surv",
      "code/2. training process/2. model architecture.R",
      "8446557a53466218b5c9699936b66a2b38f3297f8644725af696617a55b533c6",
      [
        [
          178,
          182
        ]
      ]
    ],
    [
      "surv",
      "code/2. training process/1. iterator and predictor.R",
      "7f728e043c1d5edc5d88b518247a8e61f296fe092a740d7344455c8752bd767e",
      [
        [
          103,
          109
        ],
        [
          112,
          118
        ],
        [
          135,
          149
        ],
        [
          140,
          146
        ]
      ]
    ],
    [
      "clip",
      "dataset.py",
      "48725c23b456b51644b08a2aa1307b32f136d90cd06e2d5f0af1d5cd62db00d5",
      [
        [
          32,
          53
        ]
      ]
    ],
    [
      "clip",
      "utils.py",
      "29d4da2e5a306e6913e9fe213cb5cfa585682a0f867859d9fa5852655f8ddef8",
      [
        [
          10,
          16
        ]
      ]
    ],
    [
      "clip",
      "ecg_clip.py",
      "47d5c22fe0fa0b98c5e2ffa292b1b98f4eb63cac70da86c99fe8fef4d14cf8c6",
      [
        [
          109,
          122
        ]
      ]
    ],
    [
      "clip",
      "finetune.py",
      "b4668d17f3b79bbb7978dabc6ab3ff5d48aaf46b48d1f13be5543b0e1b02f3ae",
      [
        [
          60,
          73
        ],
        [
          168,
          170
        ]
      ]
    ],
    [
      "home",
      "README.md",
      "5a3b256545add48be43b79a9ca5b88ae418d4d0ad606bf52aaf978b737c1fa99",
      [
        [
          135,
          141
        ]
      ]
    ],
    [
      "home",
      "code/suppoting-code/iterator.R",
      "6f87b3a9edfe068875b558c6be56bc0a7e785d7b9697cc168dc71583330b03f9",
      [
        [
          24,
          36
        ]
      ]
    ],
    [
      "home",
      "code/suppoting-code/architecture.R",
      "c0898b40513b0c0b590a0ee41915d05df3e9d0163c8bd596b70f8c7563d9d12d",
      [
        [
          87,
          91
        ]
      ]
    ],
    [
      "home",
      "code/all-in-one.R",
      "869ab48aa8a896a7758bfe0bb085155fc8b7a6cb0741aa59f7c1c0221ba7c83a",
      [
        [
          17,
          21
        ]
      ]
    ],
    [
      "aflong",
      "afib_long/preprocessing.py",
      "ec775f4b5c4543d68114a75a3eeb9a0ce61fc7ea8fd09b544b9546af3fa012a5",
      [
        [
          9,
          25
        ]
      ]
    ],
    [
      "aflong",
      "afib_long/data.py",
      "c01169ab8a5d90c9a09901b5b4a206da90314bf36a96d5b6062a1bd2d7ea8c65",
      [
        [
          106,
          115
        ]
      ]
    ],
    [
      "aflong",
      "scripts/predict.py",
      "dfb5961ce05201f46d0fc71d8ce54e1118fab3939a3590b99bd10b8fd188caa7",
      [
        [
          56,
          67
        ]
      ]
    ],
    [
      "aflong",
      "afib_long/models.py",
      "c76376dd520ab75ab4f41d2093fcc90f5fc65c85323d89a573666b08b56c5fe5",
      [
        [
          42,
          55
        ],
        [
          65,
          70
        ]
      ]
    ],
    [
      "aml",
      "train.py",
      "195f8cbc28cce1ea1b82c8961903d0bc253c50252a3a96ed38485f7ddadd041a",
      [
        [
          9,
          17
        ],
        [
          34,
          41
        ],
        [
          56,
          63
        ]
      ]
    ],
    [
      "fm",
      "notebooks/infer_quickstart.ipynb",
      "2c277197a30fce2c0ef4a6d435a3c0064caf5b8e6cfc611ba83a8715535c0c73",
      [
        [
          197,
          221
        ],
        [
          300,
          309
        ],
        [
          356,
          366
        ],
        [
          401,
          414
        ]
      ]
    ],
    [
      "hubert",
      "hubert_ecg/utils.py",
      "7f3cf7667150fae9b7861ec774198ab8ba9a602630180187cda2649e035691f6",
      [
        [
          43,
          50
        ],
        [
          78,
          86
        ]
      ]
    ],
    [
      "hubert",
      "hubert_ecg/dataset.py",
      "f11a8c3c209c4b2f88dc1e5caf5e369ba0c195e7676df467598175109a69e998",
      [
        [
          158,
          196
        ]
      ]
    ],
    [
      "hubert",
      "scripts/evaluate.py",
      "f3f7e6a941bb6e03f3fae297c92da0d4fdc30fb924595f6cc80e92fa3b544158",
      [
        [
          99,
          111
        ],
        [
          121,
          144
        ]
      ]
    ],
    [
      "lfm",
      "scripts/preprocess/ecg/preprocess.py",
      "cd28f1221770be13f608845df1e165817a9bbda66879a7208867ddf1f51b23fc",
      [
        [
          179,
          188
        ]
      ]
    ],
    [
      "lfm",
      "fairseq_signals/data/ecg/raw_ecg_dataset.py",
      "af380520d24edeaa66ac4da9e24c547cd9e566d0246a1bc78c3630772f491cca",
      [
        [
          266,
          273
        ],
        [
          289,
          300
        ]
      ]
    ],
    [
      "lfm",
      "fairseq_cli/inference.py",
      "a16ebc6349959cb1614141de1b660def8af729738a073382c5f11b894e329720",
      [
        [
          81,
          87
        ]
      ]
    ],
    [
      "ribeiro",
      "datasets.py",
      "d19bee381c1cbf5423d60b7c115ceb7d4966e7f917ce185b55c8436464e2f62e",
      [
        [
          23,
          26
        ],
        [
          36,
          42
        ]
      ]
    ],
    [
      "ribeiro",
      "model.py",
      "a3f173616e6937406086f390c2ba1dc431d522aa4c661d017c84073ad6ad64bd",
      [
        [
          75,
          77
        ]
      ]
    ],
    [
      "ribeiro",
      "predict.py",
      "c76275a264b7eea889cd7a7a5d86d0171f5992bd763d6cb183c5bf1408793ed4",
      [
        [
          27,
          32
        ]
      ]
    ],
    [
      "age",
      "evaluate.py",
      "0f3055845a61447bec104dad76746df7691a147cc7ea6020080782f9d0dd2eff",
      [
        [
          49,
          72
        ]
      ]
    ],
    [
      "age",
      "resnet.py",
      "1dd0155dbeb882c52110e5063688865429421c8848bb63b13bc9a021cd535a8a",
      [
        [
          32,
          38
        ]
      ]
    ],
    [
      "ptb",
      "code/utils/utils.py",
      "8a9ae12ee735af76497511db07f9414ef5ef7e6cdff96eb13b878e024115fa09",
      [
        [
          316,
          332
        ]
      ]
    ],
    [
      "ptb",
      "code/experiments/scp_experiment.py",
      "8f58e03fbf6ed830c61487cd2df84e8cf318793c3ef64637496646bc0759c024",
      [
        [
          58,
          59
        ],
        [
          114,
          116
        ]
      ]
    ],
    [
      "ptb",
      "code/models/fastai_model.py",
      "134ac943236d07ada5cebab649dfe125c7f45b497e6278915a1fbcc1757f2420",
      [
        [
          288,
          300
        ]
      ]
    ],
    [
      "lc",
      "ecg_preprocessing.py",
      "d6fa50d8375888b3d315ecfa6209d34dd4d45e7bb1893bcdbe0b03aa2d3e1014",
      [
        [
          32,
          36
        ],
        [
          53,
          57
        ]
      ]
    ],
    [
      "lc",
      "modelbuild.py",
      "b4a12a08b604158568d733b7bea2eb2ac164f6bf45f2cd465686583f5d3c2a9f",
      [
        [
          31,
          43
        ],
        [
          229,
          240
        ]
      ]
    ],
    [
      "candidate",
      "utils/analysis_pipeline.py",
      "6909c7d357c25478b02e68bc04c0c35e1255fa426c01ce7e7e0db39c2d2220d9",
      [
        [
          275,
          285
        ]
      ]
    ],
    [
      "candidate",
      "utils/ecg_signal_processor.py",
      "699e3b9d62ae5e927c8e3d50c0b8d4720cd4ba7d08affb1ee0bcd8addad217aa",
      [
        [
          55,
          73
        ],
        [
          289,
          318
        ],
        [
          330,
          352
        ]
      ]
    ],
    [
      "hw",
      "main.py",
      "b78333dfc554110ee87996b14391abaf6134f87ee0d3fc72b198ce32f4a74955",
      [
        [
          185,
          203
        ],
        [
          5,
          8
        ],
        [
          474,
          501
        ],
        [
          503,
          545
        ]
      ]
    ],
    [
      "hw",
      "dockerfile",
      "179f7c6b84024bcdf243c5e5ab65b223d104d7b6c75edb30939fa0142b5457fc",
      [
        [
          53,
          65
        ]
      ]
    ],
    [
      "hw",
      "heartwise.config",
      "1a7a1c3c479269e8337c30169a0f9ba79a7d375779967aa9356254bea2affe6a",
      [
        [
          1,
          15
        ]
      ]
    ],
    [
      "hw",
      "models/manifest.json",
      "206226ffaeb95f4325663f76fc4b6233784ed11ee49ad777a4b0fbbc2cc6ed09",
      [
        [
          12,
          27
        ],
        [
          56,
          71
        ]
      ]
    ],
    [
      "hw",
      "clsa_cvd/preprocessing.py",
      "14d5a9089b4f1625a8d593f4ea121593f55aee06d691d8fe9260c2bd52a809ea",
      [
        [
          9,
          34
        ]
      ]
    ],
    [
      "hw",
      "clsa_cvd/cli.py",
      "2a578e37c656d3d330dc6cd4a515d4f79068eefcdea6d38bab1a763835a8e9c9",
      [
        [
          23,
          35
        ]
      ]
    ],
    [
      "hw",
      "clsa_cvd/model.py",
      "c9b61f59d326bbb24baffc73d13393d869ba0eecdd76c0b28976b68feb1c17a1",
      []
    ],
    [
      "hw",
      "clsa_cvd/artifacts.json",
      "6218a0398b54cdbaa2eb0c70db5340b4228a483e6f7fc3eae430b3e1790feb33",
      []
    ],
    [
      "hw",
      "HANDOFF.md",
      "10a26a71e6d293bfdd190cda0b11818e806ddb8ed5b6990553f8352b50ae4115",
      [
        [
          111,
          112
        ]
      ]
    ],
    [
      "cvd",
      "README.md",
      "9486349b6c0d9922a0d908722990909e14077af5dd6a963783d4b017474c774b",
      [
        [
          17,
          22
        ],
        [
          91,
          100
        ]
      ]
    ],
    [
      "cvd",
      "clsa_cvd/preprocessing.py",
      "14d5a9089b4f1625a8d593f4ea121593f55aee06d691d8fe9260c2bd52a809ea",
      [
        [
          9,
          34
        ]
      ]
    ],
    [
      "cvd",
      "clsa_cvd/model.py",
      "c9b61f59d326bbb24baffc73d13393d869ba0eecdd76c0b28976b68feb1c17a1",
      [
        [
          68,
          96
        ]
      ]
    ],
    [
      "cvd",
      "clsa_cvd/cli.py",
      "edf553d623fea2e431fee2ccef323b092d9e196768f06e9fcf58c34126576099",
      []
    ],
    [
      "cvd",
      "clsa_cvd/artifacts.json",
      "6218a0398b54cdbaa2eb0c70db5340b4228a483e6f7fc3eae430b3e1790feb33",
      []
    ]
  ],
  "pull_request_88": {
    "repository": "HeartWise-AI/DeepECG_Docker",
    "commit": "a46b876ffc1d46ad64b8c04ddc8aba0dae79f4a5"
  }
}
''',
    'requirements.txt': r'''numpy==2.5.5
scipy==1.18.1
torch==2.8.0
pandas==3.1.2
statsmodels==0.15.0
bottleneck==1.6.1
wfdb==7.1.0
requests==2.34.2
''',
    'screening/factorial.py': r'''"""Crossed replay of actual preprocessing decisions plus label-free reference repairs."""

from screening_io import (
    FrozenPair,
    audit,
    base as base,
    ecg as ecg,
    exists,
    get,
    hashlib as hashlib,
    inputs as inputs,
    key as key,
    load,
    mode_masks,
    np,
    put,
    ref_flag,
    save as save,
    screen,
    screened,
    sp,
    store as store,
)
import concurrent.futures as cf


def chunks(items, n=32):
    for i in range(0, len(items), n):
        yield items[i : i + n]


def summarise(loaders, factor=None):
    mags = []
    for x, idx in loaders:
        for j in chunks(idx):
            mags.append(np.abs(np.fft.fft(sp._mv(x, j)[:, 0], axis=-1)))
    m = np.concatenate(mags)
    n = len(m)
    if factor is None:
        factor = sp.TARGET / m.mean(0).mean()
    del mags, m
    sums = np.zeros((12, 2500), np.float32)
    for x, idx in loaders:
        for j in chunks(idx):
            z = np.abs(np.fft.fft(sp._scaled(sp._mv(x, j), np.float32(factor)), axis=-1))
            z[0] += sums
            sums = np.add.accumulate(z, axis=0, out=z)[-1]
    m = sums / n
    peaks = sp._peaks(m[0])
    bands = [sp._bands(v, peaks) if peaks else [] for v in m]
    return sp._summary(factor, peaks, bands, n)


def reference():
    if exists("ref"):
        return load("ref")
    b = screen()
    items = []
    for n in ("main", "additional"):
        kk, _, _, x, ix = screened(n, b)
        sel = np.asarray([i for i in ix if ref_flag(kk[i])])
        items.append((x, sel))
    cfg = summarise(items)
    put("ref", cfg)
    audit(("frozen reference n,scale", cfg["n"], round(cfg["scale"], 6)))
    return cfg


def profiler(x):
    limb = x[:, :6]
    p = np.ptp(limb, axis=-1)
    q = np.ptp(np.quantile(limb, [0.01, 0.99], axis=-1), axis=0)
    f = np.abs(np.fft.fft(x[:, 0, ::2], axis=-1)).mean(-1)
    return np.column_stack([p[:, 0], p.mean(-1), p.max(-1), q[:, 0], q.mean(-1), f])


def bybands(x, records):
    return np.concatenate([sp._flatten(x[i : i + 1], mode_masks(s)) for i, s in enumerate(records)])


def fixed_solo(row):
    # Redetect the single-record bands under the fixed scalar, independently.
    v = row[None, ...]
    mag = np.abs(np.fft.fft(v, axis=-1))[0]
    peaks = sp._peaks(mag[0])
    return sp._flatten(v, [sp._bands(m, peaks, fast=True) if peaks else [] for m in mag])[0]


def forward(model, z, one=False):
    with model.torch.inference_mode():
        return (
            np.concatenate([model._sl_forward(t[None]) for t in z]) if one else model._sl_forward(z)
        )


def run():
    cfg = reference()
    b = screen()
    model = FrozenPair("cpu", threads=2)
    alpha = np.float32(cfg["scale"])
    beta = mode_masks(cfg)
    with cf.ProcessPoolExecutor(2) as pool:
        for nm in ("main", "additional"):
            keys, _, _, x, ix = screened(nm, b)
            keyset = set(ix)
            batch, ba = get(nm + "_sl.pkl")
            single, sa = get(nm + "_single.pkl")
            assert len(sa) == len(keys)
            # Validate order from the exact grouping implementation.
            subj = [v[0] for v in keys]
            order = np.concatenate(list(sp.groups(len(keys), 1, subj)))
            assert np.array_equal(order, np.arange(len(keys)))
            name = "ablate_" + nm
            res = load(name) if exists(name) else {}
            for batchidx, bc in zip(sp.groups(len(keys), 10000, subj), ba, strict=True):
                assert bc["n"] == len(batchidx)
                use = [i for i in batchidx if i in keyset]
                if not use:
                    continue
                B = mode_masks(bc)
                a = np.float32(bc["scale"])
                # Fixed scale only, with re-estimated group filters on original batch boundaries.
                Fb = mode_masks(summarise([(x, batchidx)], alpha))
                for j in chunks(use):
                    if all(keys[i] in res for i in j):
                        continue
                    wave = sp._mv(x, j)
                    ts = [sa[i] for i in j]
                    coeff = np.array([t["scale"] for t in ts], np.float32)
                    assert np.allclose(
                        sp.TARGET / np.abs(np.fft.fft(wave[:, 0], axis=-1)).mean(axis=1),
                        coeff,
                        rtol=1e-5,
                    )
                    y = sp._scaled(wave, a)
                    z = sp._scaled(wave, coeff[:, None, None])
                    fix = sp._scaled(wave, alpha)
                    futures = [pool.submit(fixed_solo, w) for w in fix]
                    v00 = forward(model, sp._flatten(y, B))
                    v10 = forward(model, sp._flatten(z, B))
                    v01 = forward(model, bybands(y, ts))
                    v11 = forward(model, bybands(z, ts))
                    v0 = np.asarray([batch[keys[i]] for i in j])
                    v1 = np.asarray([single[keys[i]] for i in j])
                    if max(abs(v00 - v0).max(), abs(v11 - v1).max()) > 2e-5:
                        raise ValueError("replay discrepancy")
                    fgroup = forward(model, sp._flatten(fix, Fb))
                    fdual = forward(model, sp._flatten(fix, beta))
                    fixed_one = np.concatenate(
                        [sp._flatten(sp._scaled(w[None], alpha), beta) for w in wave]
                    )
                    assert np.array_equal(sp._flatten(fix, beta), fixed_one)
                    fdual1 = forward(model, fixed_one, True)
                    fsolo = forward(model, np.stack([u.result() for u in futures]), True)
                    profiles = profiler(x[j])
                    for l, i in enumerate(j):
                        res[keys[i]] = dict(
                            A=v00[l],
                            S=v10[l],
                            F=v01[l],
                            SF=v11[l],
                            ref_batch=fgroup[l],
                            ref_single=fsolo[l],
                            locked_batch=fdual[l],
                            locked_single=fdual1[l],
                            mult=coeff[l] / a,
                            feat=profiles[l],
                            sameband=mode_masks(ts[l]) == B,
                        )
                    if len(res) % 1024 < 32:
                        put(name, res)
                        audit((nm, len(res), len(ix)))
            assert len(res) == len(ix)
            put(name, res)
            audit(("complete", nm, len(res)))


if __name__ == "__main__":
    run()
''',
    'screening/mix_test.py': r'''"""Controlled change of batch composition. No outcome-dependent case selection."""

from factorial import (
    FrozenPair,
    audit,
    chunks,
    forward,
    hashlib,
    load,
    mode_masks,
    np,
    put,
    ref_flag,
    screen,
    screened,
    sp,
)


def run():
    b = screen()
    ref = []
    cases = []
    x = []
    for n in ("main", "additional"):
        keys, _, _, wave, j = screened(n, b)
        for i in j:
            k = keys[i]
            if ref_flag(k):
                f = np.abs(np.fft.fft(wave[i, 0, ::2])).mean()
                ref.append((float(f), len(x), i))
            else:
                cases.append(
                    (hashlib.sha256(("mix-test|" + str(k[0])).encode()).digest(), len(x), i)
                )
        x.append(wave)

    def read(indices):
        return np.stack([x[k][i] for _, k, i in indices])

    probes = sorted(cases)[:1024]
    reference = sorted(ref)
    rng = np.random.default_rng(20261229)
    sub = len(reference) // 4
    c = load("ref")
    beta = mode_masks(c)
    model = FrozenPair("cpu", threads=2)
    results = []
    for block in chunks(probes, 32):
        signal = read(block)
        locked = forward(
            model,
            sp._flatten(sp._scaled(sp._mv(signal, np.arange(32)), np.float32(c["scale"])), beta),
        )
        sets = [reference, reference[:sub], reference[-sub:]]
        data = []
        for pool in sets:
            others = read([pool[j] for j in rng.choice(len(pool), 224, replace=False)])
            # A block of 32 identical probes is placed first, followed by the new companions.
            z = np.concatenate([signal, others])
            info = []
            ids, clean = next(sp.cleaned(z, np.arange(256), step=32, audit=info))
            assert np.array_equal(ids, np.arange(32))
            locked2 = forward(
                model, sp._flatten(sp._scaled(sp._mv(z, ids), np.float32(c["scale"])), beta)
            )
            np.testing.assert_array_equal(locked, locked2)
            data.append((info[0]["scale"], forward(model, clean)))
        results.append(data)
        if len(results) % 8 == 0:
            audit(("mix", len(results)))
    put("mix", results)


if __name__ == "__main__":
    run()
''',
    'screening/performance.py': r'''"""Binary discrimination, reliability and paired patient resampling of fixed predictions."""

from screening_io import audit, get, key, load, np, put, ref_flag, sys
from scipy.special import logit, expit

C = 0.197


def read():
    _, b, _, _, _ = get("enriched.pkl")
    scores = {}
    for s in ["sl", "small", "single"]:
        scores[s] = {}
        for nm in ("main", "additional"):
            scores[s].update(get(nm + "_" + s + ".pkl")[0])
    rows = [r for r in b if key(r) in scores["sl"]]
    k = [key(r) for r in rows]
    assert len(set(k)) == len(set(t[0] for t in k)) == len(k) == 24941
    z = {s: np.array([v[i] for i in k], float) for s, v in scores.items()}
    y = np.array([1 if r["e"].hi <= 40 else 0 if r["e"].lo > 40 else -1 for r in rows])
    return k, rows, z, y


def results(n, k):
    x = load(n + "_main")
    x.update(load(n + "_additional"))
    assert set(x) == set(k)
    return [x[j] for j in k]


def withfix(z, dat):
    for name in [
        "A",
        "S",
        "F",
        "SF",
        "ref_batch",
        "ref_single",
        "locked_batch",
        "locked_single",
        "mult",
        "sameband",
    ]:
        z[name] = np.array([v[name] for v in dat], float)


def estimate(p, y):
    # All ties enter simultaneously in average precision and half credit for ROC.
    assert np.isfinite(p).all() and set(y) == {0, 1}
    order = np.argsort(-p, kind="stable")
    ends = np.r_[np.flatnonzero(np.diff(p[order]) != 0), len(y) - 1]
    neg = 1.0 - y
    e = (p - y) ** 2
    a = (p >= C) * y
    b = (p < C) * neg

    def fn(w):
        t = (w * y)[order].cumsum()[ends]
        f = (w * neg)[order].cumsum()[ends]
        tp = np.diff(t, prepend=0.0)
        tn = np.diff(f, prepend=0.0)
        auc = ((t - 0.5 * tp) @ tn) / (t[-1] * f[-1])
        ap = tp @ np.divide(t, t + f, out=np.zeros(len(t)), where=(t + f) > 0) / t[-1]
        return np.array([auc, ap, w @ e / w.sum(), 100 * (w @ a) / t[-1], 100 * (w @ b) / f[-1]])

    return fn


def calibration(p, y):
    l = logit(np.clip(p, 1.0e-7, 1 - 1.0e-7))
    x = np.column_stack((np.ones(len(l)), l))

    def solve(u, o):
        beta = np.zeros(u.shape[1])
        for _ in range(100):
            pr = expit(u @ beta + o)
            delta = np.linalg.solve((u.T * (pr * (1 - pr))) @ u, u.T @ (y - pr))
            beta += delta
            if abs(delta).max() < 1e-8:
                return beta
        raise ArithmeticError("calibration")

    return np.r_[solve(x, 0.0), solve(x[:, :1], l)]


def measure(z, y, fields, B=2000):
    n = len(y)
    w = np.ones(n)
    met = [estimate(z[s], y) for s in fields]
    point = np.array([f(w) for f in met])
    cal = np.array([calibration(z[s], y) for s in fields])
    l = hi = lo_d = hi_d = None
    if B:
        rng = np.random.default_rng(202612291)
        sims = []
        for j in range(B):
            w = np.bincount(rng.integers(n, size=n), minlength=n).astype(float)
            sims.append([f(w) for f in met])
        sims = np.array(sims)
        l, hi = np.percentile(sims, [2.5, 97.5], axis=0)
        lo_d, hi_d = np.percentile(sims - sims[:, 0:1], [2.5, 97.5], axis=0)
    return dict(n=n, pos=sum(y), fields=fields, p=point, cal=cal, lo=l, hi=hi, ld=lo_d, hd=hi_d)


def check():
    p = np.array([0.8, 0.6, 0.6, 0.6, 0.1, 0.1])
    y = np.array([1, 0, 1, 0, 0, 1])
    w = np.array([1, 2, 3, 1, 1, 2])
    t = np.repeat(p, w)
    x = np.repeat(y, w)
    roc = np.mean([float(i > j) + 0.5 * (i == j) for i in t[x == 1] for j in t[x == 0]])
    ap = np.mean([x[t >= i].mean() for i in t[x == 1]])
    np.testing.assert_allclose(estimate(p, y)(w)[:2], [roc, ap])


def run(add=False):
    check()
    k, rows, z, y = read()
    valid = y >= 0
    bulk = ["sl", "small", "single"]

    def pick(u):
        return {s: a[u] for s, a in z.items()}

    if not add:
        out = {"overall": measure(pick(valid), y[valid], bulk)}
        for v in (0, 1):
            out["bound" + str(v)] = measure(z, np.where(valid, y, v), bulk, 0)
        put("metrics", out)
        audit(("overall", out["overall"]["n"], out["overall"]["pos"]))
    else:
        use = np.array([not ref_flag(i) for i in k])
        dat = results("ablate", k)
        withfix(z, dat)
        t = use & valid
        fix = measure(
            pick(t),
            y[t],
            ["sl", "single", "ref_batch", "ref_single", "locked_batch", "locked_single"],
        )
        put("metrics_fix", fix)
        audit(("heldout", fix["n"], fix["pos"]))


if __name__ == "__main__":
    run("--repair" in sys.argv)
''',
    'screening/portrait.py': r'''"""Hypothesis-generating signal measures; no clinical adjudication or score use."""

from screening_io import audit, exists, get, hosp, key, load, m, np, put, screen, screened
from scipy.signal import butter, sosfiltfilt, find_peaks

flt = butter(3, [7, 29], btype="bandpass", fs=500, output="sos")


def qrs(x):
    # Relative-energy peaks across all leads. Raw mV in +/-80 ms beat windows.
    y = sosfiltfilt(flt, x, axis=-1)
    z = np.convolve((y * y).mean(0), np.ones(32) / 32, mode="same")
    p, _ = find_peaks(z, distance=130, height=max(0.10 * np.percentile(z, 98), 1e-6))
    p = p[(p >= 60) & (p < 4940)]
    if not 5 <= len(p) <= 33:
        return [np.nan] * 5

    def measure(t):
        return np.median(np.ptp(x[:6, p[:, None] + np.arange(-t, t + 1)], axis=2), axis=1)

    a = measure(40)
    b = measure(50)
    return a[0], a.mean(), a.max(), b[0], b.max()


def linked():
    _, b, db, *_ = get("enriched.pkl")
    codes = {}
    flag = {}
    for r in b:
        ad = m.hit(db[2], r["s"], r["e"].t)
        if len(ad) == 1:
            codes[ad[0][3]] = key(r)
    for r, i in m.rows(hosp / "diagnoses_icd.csv.gz", "hadm_id icd_code icd_version"):
        h = r[i["hadm_id"]]
        if h not in codes:
            continue
        k = codes[h]
        a = flag.setdefault(k, [0, 0, 0])
        j = r[i["icd_code"]].strip().replace(".", "").upper()
        if r[i["icd_version"]] == "9":
            if j == "7823":
                a[0] = 1
            if j == "5184":
                a[1] = 1
            if j == "514":
                a[2] = 1
        elif r[i["icd_version"]] == "10":
            if j.startswith("R60"):
                a[0] = 1
            if j.startswith("J81"):
                a[1] = 1
    put("coded", flag)
    audit(("coded", len(flag)))


if __name__ == "__main__":
    if not exists("coded"):
        linked()
    b = screen()
    for n in ("main", "additional"):
        keys, _, _, x, ix = screened(n, b)
        out = load("qrs_" + n) if exists("qrs_" + n) else {}
        for i in ix:
            if keys[i] in out:
                continue
            out[keys[i]] = qrs(x[i])
            if len(out) % 3000 == 0:
                put("qrs_" + n, out)
                audit(("qrs", n, len(out)))
        put("qrs_" + n, out)
        audit(("qrs complete", n, len(out)))
''',
    'screening/reliability.py': r'''"""Paired calibration bootstrap conditional on the released predictions and reference split."""

from performance import (
    audit,
    calibration,
    expit,
    load,
    logit,
    np,
    put,
    read,
    ref_flag,
    results,
    sys,
    withfix,
)


def solver(p, y):
    u = logit(np.clip(p, 1.0e-7, 1 - 1.0e-7))
    center = calibration(p, y)

    def evaluate(w):
        a, b, c = center
        for _ in range(12):
            f = expit(a + b * u)
            r = (y - f) * w
            v = f * (1 - f) * w
            va = v @ u
            v0 = v.sum()
            vb = (v * u) @ u
            d0 = r.sum()
            d1 = r @ u
            det = v0 * vb - va * va
            da = (vb * d0 - va * d1) / det
            db = (v0 * d1 - va * d0) / det
            a += da
            b += db
            if max(abs(da), abs(db)) < 1e-8:
                break
        else:
            raise ArithmeticError()
        for _ in range(12):
            f = expit(c + u)
            dc = (w @ (y - f)) / (w @ (f * (1 - f)))
            c += dc
            if abs(dc) < 1e-8:
                break
        else:
            raise ArithmeticError()
        return np.array([a, b, c])

    return evaluate


def calc(held):
    k, rows, z, y = read()
    u = y >= 0
    if held:
        withfix(z, results("ablate", k))
        u &= np.array([not ref_flag(i) for i in k])
        out = load("metrics_fix")
    else:
        out = load("metrics")["overall"]
    n = u.sum()
    fields = out["fields"]
    f = [solver(z[s][u], y[u]) for s in fields]
    np.testing.assert_allclose([fn(np.ones(n)) for fn in f], out["cal"], atol=1e-7)
    rng = np.random.default_rng(202612291)
    sims = []
    for j in range(2000):
        ids = rng.integers(n, size=n)
        w = np.bincount(ids, minlength=n).astype(float)
        sample = np.stack([fn(w) for fn in f])
        if j < 4:
            expected = [calibration(z[s][u][ids], y[u][ids]) for s in fields]
            np.testing.assert_allclose(sample, expected, atol=1e-7)
        sims.append(sample)
    a = np.array(sims)
    put("cal_" + str(int(held)), np.percentile(a - a[:, :1], [2.5, 97.5], axis=0))
    audit(("calibration ok", n))


if __name__ == "__main__":
    calc("--repair" in sys.argv)
''',
    'screening/screening_io.py': r'''"""Local-only input access to the verified screening archive and caches."""

import os, sys, time, hashlib, json
from pathlib import Path

for k in ["OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"]:
    os.environ[k] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cohort"))
from cohort import base as base, ecg as ecg, get, hosp as hosp, key, m as m, save, store
import numpy as np
from collections import Counter
from models import spectral as sp
from models.frozen import FrozenPair


def screen():
    b = get("blinded.pkl")[1]
    return {key(r): r for r in b}


def inputs(nm, signal="mv"):
    kk, t, elig = get(nm + "_inputs.pkl")
    wave = np.load(store / (nm + "_" + signal + ".npy"), mmap_mode="r")
    assert len(kk) == len(wave)
    return kk, t, elig, wave


def file(nm):
    return "screening_" + nm + ".pkl"


def put(nm, obj):
    save(file(nm), obj)


def load(nm):
    return get(file(nm))


def exists(nm):
    return (store / file(nm)).is_file()


def audit(s):
    print(time.strftime("%H:%M:%S"), s, flush=True)


# The hash prefix is part of the fixed sample assignment.
def ref_flag(k):
    return int(hashlib.sha256(("P3-reference|" + str(k[0])).encode()).hexdigest(), 16) % 10 == 0


def mode_masks(a):
    return [[tuple(v) for v in a["bands_hz"][name]] for name in sp.LEADS]


def screened(nm, b, sig="mv"):
    kk, t, elig, x = inputs(nm, sig)
    ix = np.array([j for j, k in enumerate(kk) if k in b])
    return kk, t, elig, x, ix


def mini_test():
    b = screen()
    import torch

    # Subnormal CPU arithmetic is slow on these filters. Validate against the unmodified forward.
    check_default = "--default" in sys.argv
    torch.set_flush_denormal(not check_default)
    model = FrozenPair("cpu", threads=2)
    torch = model.torch
    from models.spectral import mini_ecg, mini_metadata

    def predict(w, z):
        logits = model.en((model._tensor(w), model._tensor(z)))
        return torch.sigmoid(logits[:, 0]).cpu().numpy()

    for nm in ("main", "additional"):
        kk, t, elig, x, ix = screened(nm, b, "adc")
        original = get(nm + "_mini.pkl")[0]
        feat, valid = mini_metadata(t, model.transformer, elig)
        assert np.array_equal(valid, elig) and np.isfinite(feat[ix]).all()
        tag = ("control_" if check_default else "mini_fast_") + nm
        result = load(tag) if exists(tag) else {}
        with torch.inference_mode():
            for s in range(0, len(ix), 32):
                j = ix[s : s + 32]
                if check_default and s >= 1056:
                    break
                if all(kk[i] in result for i in j):
                    continue
                w = mini_ecg(x, j, model.en_limit)
                pred = predict(w, feat[j])
                for ii, i in enumerate(j):
                    solo = mini_ecg(x, [i], model.en_limit)
                    z, _ = mini_metadata(t[i : i + 1], model.transformer, elig[i : i + 1])
                    assert np.array_equal(w[ii], solo[0]) and np.array_equal(z[0], feat[i])
                    single = predict(solo, z)[0]
                    result[kk[i]] = (
                        float(pred[ii]),
                        float(single),
                        bool(valid[i]),
                        original[kk[i]]["p"],
                    )
                if (s // 32) % 32 == 0:
                    put(tag, result)
                    audit(("Mini", nm, len(result), len(ix)))
        put(tag, result)
        audit(("mini done", nm, len(result)))
        if check_default:
            break


if __name__ == "__main__":
    mini_test()
''',
    'survival_example/checks.py': r'''"""Check marker alignment and export a summary of the public example.

R marker array is synthetic. By default check the Python projection against
the independently obtained R 4.6.0 SHA-256 and, if present, its binary trace.
No record-level input, prediction or checkpoint is opened by this script.
"""

import hashlib, json, os

from pathlib import Path

import numpy as np
from survival import prepared, COHORTS, sha

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ["MIMIC_ROOT"]) / "comparison_results"
MODEL = "https://github.com/Imshepherd/ECGSurvNet/blob/" + sha + "/"
SITE = {"ptb": "PTB-XL", "shaoxing": "Shaoxing", "ningbo": "Ningbo"}
LAYOUT = "38ccd1fe45ebbf1ae62c4123909aed88c8577c68942a44ef2fe7bbb837bcae9b"


def layout():
    x = np.arange(1, 50 * 4096 * 12 + 1, dtype="<i4").reshape(50, 12, 4096)
    z = prepared(np.roll(x, -1, axis=0), "published")
    assert hashlib.sha256(z.tobytes()).hexdigest() == LAYOUT
    ref = DATA / "survival_lay.bin"
    if ref.exists():
        assert np.array_equal(np.fromfile(ref, dtype="<i4"), z.ravel())
    sources = (z - 1) // (12 * 4096)
    slots = (np.arange(50) + 1) % 50
    own = (sources == slots[:, None, None]).sum((1, 2))
    assert own.tolist() == [33600, 18048, 2496] + 47 * [0]
    assert np.bincount([np.unique(v).size for v in sources]).tolist() == [0, 0, 27, 23]
    return own[:3] / (12 * 4096)


def load(tag):
    return json.loads((DATA / ("survival_" + tag + ".json")).read_text("utf8"))


def render():
    a, b, c = layout()
    ref = load("reference")
    rows = []
    sub = []
    modes = []
    one_checks = []
    bs = []
    total = tests = control = absent = 0
    dmax = cmax = 0.0
    for site, (n, _) in COHORTS.items():
        v = load(site + "_gpu")
        assert v["records"] == v["all"]["n"] == n
        assert v["mode"] == "gpu" and v["blocks"] == (n + 99) // 100
        assert v["none"]["n"] + v["own"]["n"] == n
        assert ref[site]["geometry"] and ref[site]["waveforms"] == v["reference"]["n"] == 36
        assert v["control"]["n"] == 100
        assert max(v["reference"]["max"], v["control"]["max_abs"]) < 2e-5
        dmax = max(dmax, v["reference"]["max"])
        cmax = max(cmax, v["control"]["max_abs"])
        tests += v["reference"]["n"]
        control += v["control"]["n"]
        absent += v["none"]["n"]
        total += n
        q = v["all"]
        rows.append(
            [
                SITE[site],
                f"{n:,}",
                f"{v['none']['n']:,}",
                f"{q['mean_abs']:.3f}",
                f"{q['median_abs']:.3f}",
                f"{q['p95_abs']:.3f}",
                f"{q['rho']:.3f}",
            ]
        )
        r, s, t = v["first"], v["own"], v["none"]
        sub.append(
            [SITE[site]]
            + [f"{u['median_abs']:.3f} ({u['n']:,})" for u in (r, s, t)]
            + [f"{v['reference']['max']:.2g}", f"{v['control']['max_abs']:.2g}"]
        )
        w = load("modes_" + site)
        assert w["records"] == n and w["network_single"] == 1
        assert w["reference"]["n_per_mode"] == 36 and max(w["reference"]["maxima"]) < 2e-5
        one_checks.extend(w["reference"]["maxima"])
        bs.append(w["batch_single"]["rho"])
        for k, title in [
            ("batch_single", "Batch and singleton"),
            ("batch_crop", "Batch and record-wise crop"),
            ("single_crop", "Singleton and record-wise crop"),
        ]:
            q = w[k]
            assert q["n"] == n
            modes.append(
                [
                    SITE[site],
                    title,
                    f"{q['mean_abs']:.3f}",
                    f"{q['median_abs']:.3f}",
                    f"{q['p95_abs']:.3f}",
                    f"{q['rho']:.3f}",
                ]
            )
    assert total == 65258 and control == 300 and tests == 108

    (DATA / "survival_checks.json").write_text(
        json.dumps(
            dict(
                exchanges=rows,
                positions=sub,
                modes=modes,
                largest_native_difference=max(one_checks),
                missing_source=absent,
                records=total,
                largest_control_difference=cmax,
            ),
            indent=2,
        ),
        "utf8",
    )


if __name__ == "__main__":
    render()
''',
    'survival_example/layout.R': r'''# Synthetic position trace. No ECG data, model weights, or external libraries.
# Match the public survival_risk_predict dimensions, including a nontrivial order.
n <- 50L
d <- c(4096L,12L,1L,n)
x <- array(seq_len(prod(d)),dim=d)
y <- x[648L:3447L,,,,drop=FALSE]
j <- c(2L:n,1L)
z <- array(y[,,,j,drop=FALSE],dim=d)
origins <- (z-1L) %/% (4096L*12L)+1L
counts <- vapply(seq_len(n),function(i) sum(origins[,,,i] == j[i]),integer(1))
parts <- vapply(seq_len(n),function(i) length(unique(c(origins[,,,i]))),integer(1))
stopifnot(identical(counts,as.integer(c(33600,18048,2496,rep(0,47)))))
stopifnot(sum(parts==2L)==27L, sum(parts==3L)==23L)
local <- y[,,,j,drop=FALSE]
stopifnot(all(vapply(seq_len(n),function(i) all((local[,,,i]-1L) %/% (4096L*12L)+1L == j[i]),logical(1))))
args <- commandArgs(trailingOnly=TRUE)
if (length(args) == 1L) {
  stopifnot(!file.exists(args[[1]]))
  writeBin(as.integer(z),args[[1]],size=4L,endian="little")
}
cat("R layout assertions passed on all 50 positions.\n")
''',
    'survival_example/prediction.py': r'''"""Independent float32 inference translation for one hash-locked public graph.

The original Apache MXNet predictive subgraph ends at final_pred. The training
Cox loss and labels are never evaluated. For numerical checks use survival.py.
"""

import ast, hashlib, json, struct
from pathlib import Path
import numpy as np
from survival import files


def arrays(data):
    """Read dense float32 arrays only. The file is hash-checked before parsing."""
    offset = 0

    def read(fmt):
        nonlocal offset
        result = struct.unpack_from("<" + fmt, data, offset)
        offset += struct.calcsize("<" + fmt)
        return result

    if read("QQQ") != (0x112, 0, 274):
        raise ValueError("Invalid archive")
    values = []
    for _ in range(274):
        magic, kind, dims = read("III")
        if (magic, kind) != (0xF993FAC9, 0) or dims not in (1, 2, 4):
            raise ValueError("Invalid array")
        shape = read("Q" * dims)
        dev, number, dtype = read("III")
        if dtype != 0:
            raise ValueError("Invalid dtype")
        size = int(np.prod(shape))
        arr = np.frombuffer(data, "<f4", size, offset).copy().reshape(shape)
        offset += size * 4
        values.append(arr)
    if read("Q") != (274,):
        raise ValueError("Invalid names")
    names = []
    for i in range(274):
        n = read("Q")[0]
        name = data[offset : offset + n].decode("ascii")
        names.append(name.split(":")[1])
        offset += n
    if offset != len(data) or len(set(names)) != 274:
        raise ValueError("Unexpected names")
    return dict(zip(names, values))


class Alternate:
    def __init__(self, folder, device="cpu", micro=4, fuse=True):
        import torch as t
        import torch.nn.functional as F

        t.set_num_threads(2)
        t.set_num_interop_threads(1)
        self.t = t
        self.micro = micro
        self.fuse = fuse
        self.device = device
        self.F = F
        if device == "cuda":
            t.backends.cudnn.benchmark = False
            t.backends.cudnn.allow_tf32 = False
            t.backends.cuda.matmul.allow_tf32 = False
            t.backends.cudnn.deterministic = True
        raw = {}
        for name, digest in files.items():
            b = (folder / "surv" / name).read_bytes()
            if hashlib.sha256(b).hexdigest() != digest:
                raise ValueError("Invalid model")
            raw[name] = b
        spec = json.loads(raw["ECGSurvNet-symbol.json"])["nodes"][:456]
        if spec[-1]["name"] != "final_pred":
            raise ValueError("Unknown output")
        data = arrays(raw["ECGSurvNet-0000.params"])
        self.steps = []
        self.last = {}
        params = set()
        for i, node in enumerate(spec):
            op = node["op"]
            if op == "null" or i < 4:
                continue
            ix = [x[0] for x in node["inputs"]]
            args = node.get("attrs", {})
            weights = []
            for addr in ix[1:]:
                if spec[addr]["op"] == "null":
                    name = spec[addr]["name"]
                    params.add(name)
                    weights.append(t.from_numpy(data[name]))
            config = None
            use = [ix[0]]
            if op == "Convolution":
                config = (ast.literal_eval(args["stride"]), ast.literal_eval(args["pad"]))
                if len(weights) == 1:
                    weights.append(None)
            elif op == "BatchNorm":
                gamma, beta, mean, var = weights
                eps = float(args["eps"])
                if args["fix_gamma"] == "1":
                    gamma = t.ones_like(gamma)
                if fuse and spec[ix[0]]["op"] == "Convolution":
                    # Fold the affine transform into the preceding convolution.
                    a = gamma.double() / (var.double() + eps).sqrt()
                    c = beta.double() - a * mean.double()
                    prev = self.steps[-1]
                    if prev[0] != ix[0] or prev[1] != "Convolution" or prev[4][1] is not None:
                        raise ValueError("Unrecognized BN path")
                    prev[4] = [(a[:, None, None, None] * prev[4][0].double()).float(), c.float()]
                    prev[0] = i
                    continue
                weights = [mean, var, gamma, beta]
                config = eps
            elif op == "LeakyReLU":
                config = float(args["slope"])
            elif op == "Pooling":
                if args["pool_type"] != "avg":
                    raise ValueError("Unexpected pooling")
                config = (ast.literal_eval(args["kernel"]), ast.literal_eval(args["stride"]))
            elif op == "elemwise_add":
                use = ix
            elif op == "mean":
                if args["axis"] != "3":
                    raise ValueError("Unexpected reduction")
            elif op != "FullyConnected":
                raise ValueError("Unsupported operation: " + op)
            self.steps.append([i, op, use, config, weights])
        if len(params) != 274:
            raise ValueError("Incomplete weight set")
        for i, op, use, c, w in self.steps:
            for a in use:
                self.last[a] = i
            for j, v in enumerate(w):
                if v is not None:
                    w[j] = v.to(device)
        for step in self.steps:
            step.append([a for a in step[2] if self.last[a] == step[0]])

    def forward(self, x):
        F = self.F
        values = {3: x}
        for i, op, use, c, w, release in self.steps:
            a = values[use[0]]
            if op == "Convolution":
                out = F.conv2d(a, w[0], w[1], c[0], c[1])
            elif op == "BatchNorm":
                out = F.batch_norm(a, *w, training=False, eps=c)
            elif op == "LeakyReLU":
                out = F.leaky_relu(a, c)
            elif op == "Pooling":
                out = F.avg_pool2d(a, *c)
            elif op == "elemwise_add":
                out = a + values[use[1]]
            elif op == "mean":
                out = a.mean(3, keepdim=True)
            elif op == "FullyConnected":
                out = F.linear(a.flatten(start_dim=1), w[0])
            else:
                raise ValueError(op)
            values[i] = out
            for p in release:
                del values[p]
        return out[:, 0]

    def __call__(self, data):
        t = self.t
        out = []
        with t.inference_mode():
            for i in range(0, len(data), self.micro):
                data_i = t.from_numpy(
                    np.ascontiguousarray(data[i : i + self.micro], dtype=np.float32)
                ).to(self.device)
                y = self.forward(data_i.unsqueeze(1))
                out.append(y)
            return t.cat(out).cpu().numpy().copy()
''',
    'survival_example/replay.py': r'''"""Record alignment probe. Only the three pre-declared public wave sets are supported.

Use replay.py --mode reference --fetch to acquire pinned public artifacts
and create the MXNet cross-check on the local machine. Intermediate values and
waveforms must not be redistributed.
"""

from pathlib import Path
import argparse, os, sys, hashlib, time, json
from survival import (
    runtime,
    provenance,
    verify_geometry,
    prepared,
    native_pack,
    COHORTS,
    load_pair,
    synthetic,
    measures,
    np,
)

here = Path(__file__).resolve().parent
db = Path(os.environ["MIMIC_ROOT"])
out = db / "comparison_results"
cache = here / "source_cache"
base = db / "validation_results"
SLOTS = [0, 1, 2, 11, 23, 31, 41, 49]


def save(obj, name):
    file = out / ("survival_" + name + ".json")
    other = file.with_suffix(".writing")
    other.write_text(json.dumps(obj, allow_nan=False, indent=1), "utf8")
    other.replace(file)


def load(name):
    return json.loads((out / ("survival_" + name + ".json")).read_text("utf8"))


def combined(site, j):
    """Uniform start and reproducible independent shuffles inside each block of 100."""
    n, seed = COHORTS[site]
    off = int(np.random.Generator(np.random.PCG64(seed)).integers(n))
    vals, valid = load_pair(base / (site + ".npy"), n, off + 100 * j, min(100, n - 100 * j))
    rng = np.random.Generator(np.random.PCG64(seed + 1234567 * (1 + j)))
    idx = rng.permutation(100)
    return vals[idx], valid[idx]


def inputs(x):
    """Paired batches A and B. Slot i keeps its target from A and swaps 49 companions.
    In B all positions beyond slot 3 contain no contribution from their own row,
    hence they also give the same projection as the matched counterfactual.
    """
    src = np.concatenate([prepared(x[:50], "published"), prepared(x[50:], "published")])
    own = provenance()[:3]
    extra = np.concatenate([np.where(own, src[:3], src[50:53]), np.where(own, src[50:53], src[:3])])
    return np.concatenate([src, extra])


def geometry(x, z, full):
    for idx in range(100) if full else (0, 1, 2, 15, 49, 50, 51, 52, 73, 99):
        i = idx % 50
        p = 50 if idx < 50 else 0
        b = x[p : p + 50].copy()
        b[i] = x[idx]
        counter = 100 + i + 3 * (idx // 50) if i < 3 else p + i
        assert np.array_equal(z[counter], prepared(b, "published")[i])
        assert np.array_equal(prepared(x[idx : idx + 1], "crop")[0], prepared(b, "crop")[i])


def reference(assets):
    data = {"synthetic": synthetic(assets)}
    for s, (n, seed) in COHORTS.items():
        rows = []
        for j in [0, n // 200, (n + 99) // 100 - 1]:
            x, _ = combined(s, j)
            z = inputs(x)
            geometry(x, z, full=(j == 0))
            idx = [0, 1, 2, 9, 24, 47, 50, 99, 100, 101, 102, 104]
            val = native_pack(assets, z[idx])
            rows.append((np.array([j]), np.array(idx), val))
            print(s, "reference", len(rows), flush=True)
        # Store no identifiers, but keep all reference model outputs local only.
        np.savez(
            out / ("survival_ref_" + s + ".npz"),
            j=[a.item() for a, i, v in rows],
            idx=[i for a, i, v in rows],
            values=[v for a, i, v in rows],
        )
        data[s] = dict(waveforms=36, geometry=True)
    save(data, "reference")


def verify(s, net):
    d = np.load(out / ("survival_ref_" + s + ".npz"), allow_pickle=False)
    diff = []
    for j, ix, ref in zip(d["j"], d["idx"], d["values"]):
        x, _ = combined(s, int(j))
        z = inputs(x)
        y = net(z)[ix]
        diff.extend(abs(y - ref))
    d.close()
    diff = np.asarray(diff, dtype=float)
    if not np.max(diff) < 2e-5:
        raise ValueError("Reference discrepancy")
    return {"n": len(diff), "max": float(np.max(diff)), "mean": float(np.mean(diff))}


def crop_control(site, net):
    """Each slot in each 50-record half is tested in a two-row forward.

    The alternative half keeps the target at its own position. The pointwise
    crop makes all remaining 48 rows outside that microbatch irrelevant.
    """
    x, _ = combined(site, 0)
    tmp = prepared(x, "crop")
    idx = np.arange(100)
    pos = np.column_stack((idx, 50 * (idx // 50) + (idx + 1) % 50))
    alt = pos.copy()
    alt[:, 1] = (alt[:, 1] + 50) % 100
    assert not np.any(alt[:, 1] == pos[:, 1])
    p0 = net(tmp[pos.ravel()])[::2]
    p1 = net(tmp[alt.ravel()])[::2]
    if not np.allclose(p0, p1, rtol=0.0, atol=2e-5):
        raise RuntimeError("Failed negative control")
    return dict(n=int(len(p0)), max_abs=float(np.abs(p1 - p0).max()))


def run(s, net, limit, tag):
    n, seed = COHORTS[s]
    checks = verify(s, net)
    total = (n + 99) // 100
    if limit:
        total = min(limit, total)
    mask = provenance()
    results = []
    t0 = time.monotonic()
    start = 0
    source = base / (s + ".npy")
    key = [source.stat().st_size, source.stat().st_mtime_ns, n, seed, total, net.micro]
    for py in ("survival.py", "replay.py", "prediction.py"):
        key.extend(hashlib.sha256((here / py).read_bytes()).digest())
    chk = out / ("survival_chk_" + s + "_" + tag + ".npz")
    if chk.is_file():
        with np.load(chk, allow_pickle=False) as f:
            assert np.array_equal(key, f["key"])
            start = int(f["next"])
            r = f["r"]
            assert r.shape == (min(100 * start, n), 3)
            results.append(r)
        print("Resumed from block", start, flush=True)
    positions = np.arange(100) % 50
    for j in range(start, total):
        x, valid = combined(s, j)
        z = inputs(x)
        if j == 0:
            geometry(x, z, False)
        q = net(z)
        if q.shape != (106,) or not np.all(np.isfinite(q)):
            raise ValueError("Outputs")
        before = q[:100]
        after = np.concatenate([q[50:100], q[:50]])
        after[:3] = q[100:103]
        after[50:53] = q[103:106]
        results.append(np.stack([positions, before, after], axis=1)[valid])
        if j % 10 == 0 or j + 1 == total:
            part = chk.with_suffix(".new")
            with part.open("wb") as f:
                np.savez(f, key=key, next=j + 1, r=np.concatenate(results))
            part.replace(chk)
            print(s, j + 1, total, "blocks", round(time.monotonic() - t0, 1), "s", flush=True)
    block = np.concatenate(results)
    assert len(block) == min(n, total * 100)
    report = {"reference": checks, "records": len(block), "blocks": total, "mode": tag}
    if tag.startswith("gpu"):
        report["control"] = crop_control(s, net)
    for k, m in [
        ("first", block[:, 0] == 0),
        ("own", block[:, 0] < 3),
        ("none", block[:, 0] >= 3),
        ("all", block[:, 0] >= 0),
    ]:
        report[k] = measures(block[m, 1], block[m, 2])
        report[k]["above_001"] = int(np.sum(abs(block[m, 1] - block[m, 2]) > 0.01))
    save(report, s + "_" + tag)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["reference", "cpu", "gpu", "verify"])
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--site", choices=list(COHORTS))
    ap.add_argument("--limit", type=int)
    ap.add_argument("--micro", type=int, default=2)
    a = ap.parse_args()
    out.mkdir(exist_ok=True, parents=True)
    verify_geometry()
    if a.mode == "reference":
        return reference(runtime(cache, a.fetch))
    assert not a.fetch
    sites = [a.site] if a.site else list(COHORTS)
    if a.mode == "cpu" or a.mode == "verify":
        sys.path.insert(0, str(here.parent / "validation" / "ort"))
        from runtime_cpu import Host

        net = Host(cache, micro=2, threads=2)
    else:
        if a.micro != 2:
            raise ValueError("Use two-row inference for both partner controls")
        from resource_limits import budget, configure

        budget()
        sys.path.insert(0, str(here.parent / "validation" / "gpu"))
        configure()
        from prediction import Alternate

        net = Alternate(cache, device="cuda", micro=a.micro)
    for s in sites:
        if a.mode == "verify":
            print(s, verify(s, net), flush=True)
        else:
            tag = a.mode + ("_limited" + str(a.limit) if a.limit else "")
            status = run(s, net, a.limit, tag)
            print(s, status["reference"], flush=True)


if __name__ == "__main__":
    main()
''',
    'survival_example/resource_limits.py': r'''"""Local Win64 memory budget guard for the optional CUDA replay."""

import ctypes as ct
from ctypes import wintypes as wt
import os, time, threading, subprocess


def space():
    state = (ct.c_ulonglong * 8)()
    state[0] = ct.sizeof(state)
    if not ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(state)):
        raise OSError("Cannot read memory")
    return (state[2] >> 20, state[4] >> 20)


def free_gpu():
    return int(
        subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits", "-i", "0"],
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=6,
        ).strip()
    )


def stop(msg):
    print(msg, flush=True)
    os._exit(92)


def budget():
    start = free_gpu()
    reserve = max(start - 1130, 1450)
    if start < 2200 or space()[1] < 6000:
        stop("Insufficient starting headroom")
    print("Starting memory check", space(), start, "reserve", reserve, flush=True)

    def guard():
        i = 0
        while True:
            try:
                if space()[1] < 3650:
                    stop("System commit guard")
                if i % 20 == 0:
                    f = free_gpu()
                    if f < reserve:
                        stop("GPU memory guard")
                i += 1
                time.sleep(0.2)
            except Exception:
                stop("Memory telemetry unavailable")

    threading.Thread(target=guard, daemon=True).start()
    return reserve


def configure():
    import torch

    torch.cuda.set_per_process_memory_fraction(0.045, device=0)
    torch.set_num_threads(1)
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
''',
    'survival_example/runtime_cpu.py': r'''"""CPU-only implementation of the approved final_pred graph, FP32 inference only."""

import ast, hashlib, json
import numpy as np
from prediction import arrays
from survival import files


class Host:
    def __init__(self, folder, micro=2, threads=2):
        import onnx
        from onnx import helper as h, numpy_helper as nh
        import onnxruntime as ort

        self.micro = micro
        raw = {}
        for k, digest in files.items():
            b = (folder / "surv" / k).read_bytes()
            if hashlib.sha256(b).hexdigest() != digest:
                raise ValueError("Invalid model")
            raw[k] = b
        spec = json.loads(raw["ECGSurvNet-symbol.json"])["nodes"][:456]
        if spec[-1]["name"] != "final_pred":
            raise ValueError("Unknown output")
        weights = arrays(raw["ECGSurvNet-0000.params"])
        ops = []
        init = []
        seen = set()
        for i, node in enumerate(spec):
            if i <= 3:
                continue
            op = node["op"]
            name = node["name"]
            args = node.get("attrs", {})
            src = [spec[x[0]]["name"] for x in node["inputs"]]
            if op == "null":
                a = weights[name]
                if name.endswith("_gamma") and args.get("fix_gamma") == "1":
                    a = np.ones_like(a)
                init.append(nh.from_array(a, name))
                seen.add(name)
                continue
            kw = {}
            if op == "Convolution":
                op = "Conv"
                pad = ast.literal_eval(args["pad"])
                kw = {
                    "pads": pad + pad,
                    "kernel_shape": ast.literal_eval(args["kernel"]),
                    "strides": ast.literal_eval(args["stride"]),
                }
            elif op == "BatchNorm":
                op = "BatchNormalization"
                kw["epsilon"] = float(args["eps"])
            elif op == "LeakyReLU":
                op = "LeakyRelu"
                kw["alpha"] = float(args["slope"])
            elif op == "Pooling":
                assert args["pool_type"] == "avg"
                op = "AveragePool"
                kw = {
                    "kernel_shape": ast.literal_eval(args["kernel"]),
                    "strides": ast.literal_eval(args["stride"]),
                }
            elif op == "elemwise_add":
                op = "Add"
            elif op == "mean":
                assert args["axis"] == "3"
                op = "ReduceMean"
                kw["axes"] = [3]
                kw["keepdims"] = 1
            elif op == "FullyConnected":
                ops.append(h.make_node("Flatten", [src[0]], ["flatten"], axis=1))
                src[0] = "flatten"
                op = "Gemm"
                kw["transB"] = 1
            else:
                raise ValueError("Unknown operator: " + op)
            ops.append(h.make_node(op, src, [name], **kw))
        assert len(seen) == 274
        x = h.make_tensor_value_info("data", onnx.TensorProto.FLOAT, [None, 1, 12, 4096])
        y = h.make_tensor_value_info("final_pred", onnx.TensorProto.FLOAT, [None, 1])
        model = h.make_model(
            h.make_graph(ops, "survival_example", [x], [y], init),
            opset_imports=[h.make_opsetid("", 15)],
        )
        model.ir_version = 8
        onnx.checker.check_model(model)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.session = ort.InferenceSession(
            model.SerializeToString(), sess_options=opts, providers=["CPUExecutionProvider"]
        )

    def __call__(self, data):
        out = []
        for i in range(0, len(data), self.micro):
            a = np.ascontiguousarray(data[i : i + self.micro, None, :, :], dtype=np.float32)
            out.append(self.session.run(["final_pred"], {"data": a})[0][:, 0])
        return np.concatenate(out)
''',
    'survival_example/singletons.py': r'''"""One-record inference modes for the public tutorial. No clinical endpoints.

Each call to the predictive network receives exactly one record. Device-side
execution graphs reuse kernels, never the values of previous records.
"""

import argparse, hashlib, os, sys, time
from pathlib import Path
from survival import runtime, prepared, COHORTS, Predictor, measures, np
from replay import out, base, cache, combined, inputs, save, here
from resource_limits import budget, configure


def check_archive(path, **items):
    tmp = path.with_suffix(".writing")
    with tmp.open("wb") as f:
        np.savez(f, **items)
    tmp.replace(path)


def sample(site):
    n, _ = COHORTS[site]
    for j in (0, n // 200, (n + 99) // 100 - 1):
        x, valid = combined(site, j)
        ids = np.flatnonzero(valid)
        ids = ids[np.linspace(0, len(ids) - 1, 12, dtype=int)]
        assert len(np.unique(ids)) == 12
        yield j, x, valid, ids


def archive(site):
    return out / ("survival_modes_ref_" + site + ".npz")


def native(sites):
    assets = runtime(cache)
    with Predictor(assets, 1, 4096) as p, Predictor(assets, 1, 2800) as q:
        for site in sites:
            pack = []
            for j, x, valid, ids in sample(site):
                z = inputs(x)[:100]
                cmp = []
                for ident in ids:
                    xx = x[ident : ident + 1]
                    yy = prepared(xx, "published")
                    zz = prepared(xx, "crop")
                    cmp.append([p(z[ident : ident + 1])[0], p(yy)[0], q(zz)[0]])
                pack.append(cmp)
            pack = np.array(pack)
            assert pack.shape == (3, 12, 3) and np.isfinite(pack).all()
            check_archive(archive(site), native=pack)
            print(site, "MXNet CPU single-row probes", pack.size, flush=True)


class One:
    """Static CUDA tensors have N=1. Eager mode uses the identical shape."""

    def __init__(self, net, length, graph):
        self.net = net
        self.length = length
        self.graph = graph
        if not graph:
            return
        t = net.t
        with t.inference_mode():
            self.row = t.zeros((1, 1, 12, length), dtype=t.float32, device="cuda")
            stream = t.cuda.Stream()
            stream.wait_stream(t.cuda.current_stream())
            with t.cuda.stream(stream):
                for _ in range(3):
                    self.out = net.forward(self.row)
            t.cuda.current_stream().wait_stream(stream)
            self.trace = t.cuda.CUDAGraph()
            with t.cuda.graph(self.trace, stream=stream):
                self.out = net.forward(self.row)
            assert self.out.shape == (1,)

    def __call__(self, x):
        if x.ndim != 3 or x.shape[1:] != (12, self.length):
            raise ValueError("Input geometry")
        if not self.graph:
            return self.net(x)
        t = self.net.t
        with t.inference_mode():
            data = t.from_numpy(np.ascontiguousarray(x[:, None, :, :], dtype=np.float32)).to("cuda")
            ans = t.empty((len(x),), device="cuda", dtype=t.float32)
            for k in range(len(x)):
                self.row.copy_(data[k : k + 1])
                self.trace.replay()
                ans[k : k + 1].copy_(self.out)
            return ans.cpu().numpy().copy()


def anchor(site):
    n, seed = COHORTS[site]
    file = base / (site + ".npy")
    key = [file.stat().st_size, file.stat().st_mtime_ns, n, seed, (n + 99) // 100, 2]
    for name in ("survival.py", "replay.py", "prediction.py"):
        key.extend(hashlib.sha256((here / name).read_bytes()).digest())
    with np.load(out / ("survival_chk_" + site + "_gpu.npz"), allow_pickle=False) as f:
        assert np.array_equal(f["key"], key) and int(f["next"]) == (n + 99) // 100
        r = f["r"]
    if r.shape != (n, 3) or not np.isfinite(r).all():
        raise ValueError("Reference score set")
    return key, r


def modes(x):
    xx = prepared(x, "local")
    yy = prepared(x, "crop")
    # Every record's original singleton path recycles its own vector.
    for i in range(len(x)):
        assert np.array_equal(xx[i], prepared(x[i : i + 1], "published")[0])
    return xx, yy


def validate(site, ref, legacy, short):
    with np.load(archive(site), allow_pickle=False) as f:
        cpu = f["native"]
    rows = []
    for j, x, valid, ids in sample(site):
        a, b = modes(x[ids])
        at = j * 100 + np.cumsum(valid)[ids] - 1
        assert np.array_equal(ref[at, 0], ids % 50)
        rows.append(np.column_stack([ref[at, 1], legacy(a), short(b)]))
    diff = np.abs(cpu - np.asarray(rows))
    if not diff.shape == (3, 12, 3) or not np.isfinite(diff).all() or diff.max() >= 2e-5:
        raise ValueError("Single-input CPU-GPU disagreement")
    return {"n_per_mode": 36, "maxima": np.max(diff, axis=(0, 1)).tolist()}


def run(site, legacy, short, graph):
    n, seed = COHORTS[site]
    key, ref = anchor(site)
    checks = validate(site, ref, legacy, short)
    print(site, "verified", checks, flush=True)
    key.extend(hashlib.sha256(Path(__file__).read_bytes()).digest())
    key.append(int(graph))
    total = (n + 99) // 100
    path = out / ("survival_modes_chk_" + site + "_" + ("trace" if graph else "direct") + ".npz")
    start = 0
    collected = []
    if path.exists():
        with np.load(path, allow_pickle=False) as f:
            assert np.array_equal(f["key"], key)
            start = int(f["next"])
            block = f["pair"]
            assert block.shape == (min(100 * start, n), 2)
            collected.append(block)
        print(site, "resuming block", start, flush=True)
    t0 = time.monotonic()
    for j in range(start, total):
        x, valid = combined(site, j)
        a, b = modes(x[valid])
        pair = np.column_stack([legacy(a), short(b)])
        assert np.array_equal(ref[100 * j : 100 * j + len(pair), 0], np.flatnonzero(valid) % 50)
        if pair.shape != (int(valid.sum()), 2) or not np.isfinite(pair).all():
            raise ValueError("Invalid score")
        collected.append(pair)
        if j % 10 == 0 or j + 1 == total:
            check_archive(path, key=key, next=j + 1, pair=np.concatenate(collected))
            print(site, j + 1, total, "blocks", round(time.monotonic() - t0, 1), "s", flush=True)
    pair = np.concatenate(collected)
    if pair.shape != (n, 2) or not np.isfinite(pair).all():
        raise ValueError("Incomplete pair")
    score = ref[:, 1]
    result = {
        "reference": checks,
        "records": n,
        "cuda_graph": graph,
        "network_single": 1,
        "batch_single": measures(score, pair[:, 0]),
        "batch_crop": measures(score, pair[:, 1]),
        "single_crop": measures(pair[:, 0], pair[:, 1]),
    }
    save(result, "modes_" + site)
    print(site, "complete", n, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["native", "gpu"], required=True)
    ap.add_argument("--site", choices=list(COHORTS))
    ap.add_argument("--direct", action="store_true", help="Use eager one-row CUDA evaluation")
    opt = ap.parse_args()
    sites = [opt.site] if opt.site else list(COHORTS)
    budget()
    if opt.mode == "native":
        return native(sites)
    sys.path.insert(0, str(here.parent / "validation" / "gpu"))
    configure()
    from prediction import Alternate

    net = Alternate(cache, device="cuda", micro=1)
    graph = not opt.direct
    legacy = One(net, 4096, graph)
    short = One(net, 2800, graph)
    for site in sites:
        run(site, legacy, short, graph)


if __name__ == "__main__":
    main()
''',
    'survival_example/survival.py': r'''"""ECGSurvNet public tutorial, inference-only synthetic control.

No protected weights, source code or patient data are bundled. Requires Windows
x64 and Python >=3.10 with NumPy. Use --fetch only for the three hash-pinned
public artifacts identified below. The legacy runtime is for offline replication,
not clinical use. No arbitrary model, plug-in, or pickle loading is supported.
"""

from pathlib import Path
import argparse, ctypes as ct, hashlib, json, os, sys, zipfile
from urllib.request import urlopen
import numpy as np

root = Path(__file__).resolve().parent
repo = "https://raw.githubusercontent.com/Imshepherd/ECGSurvNet/"
sha = "68e3b7c58491a38d731d43626f98443e53d035a5"
files = {
    "ECGSurvNet-0000.params": "91a7aaabc9dab9cc4217eed1b597657fc8ee73646f6dc0519a9f5a46fedd7d85",
    "ECGSurvNet-symbol.json": "a7acce153445dc84f3967cf718ee5bff04595e60f0f61e26ba71d9a03bbd0c83",
}
wheel = "mxnet-1.3.0-1-py2.py3-none-win_amd64.whl"
package = (
    "https://files.pythonhosted.org/packages/a4/a5/c6a0c83880f5fbc723d52af86349076de062c56c223c7d63622b2d9289e8/"
    + wheel
)
digest = "8c4f49bc7f33e42ae6d3fff0ab364c36edc49144b362e619af73d202e3178e2b"


def checked(path, url, expected, fetch):
    if path.is_file():
        b = path.read_bytes()
    elif fetch:
        with urlopen(url, timeout=120) as r:
            b = r.read(32 * 1024**2)
    else:
        raise FileNotFoundError("Run once with --fetch or supply the pinned public files")
    if hashlib.sha256(b).hexdigest() != expected:
        raise ValueError("Unexpected artifact: " + path.name)
    if not path.is_file():
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(b)
    return b


def runtime(folder, fetch=False):
    if os.name != "nt" or ct.sizeof(ct.c_void_p) != 8:
        raise OSError("This reference runtime is Win64 only")
    for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MXNET_CPU_WORKER_NTHREADS"):
        os.environ[k] = "1"
    os.environ["MXNET_ENGINE_TYPE"] = "NaiveEngine"
    checked(folder / wheel, package, digest, fetch)
    with zipfile.ZipFile(folder / wheel) as z:
        for f in (
            "libgcc_s_seh-1.dll",
            "libgfortran-3.dll",
            "libmxnet.dll",
            "libopenblas.dll",
            "libquadmath-0.dll",
        ):
            b = z.read("mxnet/" + f)
            target = folder / "mxnet" / f
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(b)
            if target.read_bytes() != b:
                raise ValueError("Runtime mismatch")
    dll = ct.CDLL(str((folder / "mxnet/libmxnet.dll").resolve()), winmode=0x00000100 | 0x00000800)
    val = ct.c_int()
    if dll.MXGetVersion(ct.byref(val)) or val.value != 10300:
        raise ValueError("Reference runtime mismatch")
    sources = {
        f: checked(folder / "surv" / f, repo + sha + "/model/ECGSurvNet/" + f, d, fetch)
        for f, d in files.items()
    }
    return dll, sources


uint = ct.c_uint
ptr = ct.c_void_p
strptr = ct.c_char_p
fptr = ct.POINTER(ct.c_float)
iptr = ct.POINTER(uint)


class Predictor:
    """Same graph, parameters and final_pred_output as the original R example."""

    def __init__(self, assets, n, time_points):
        self.lib, sources = assets
        self.shape = (n, 1, 12, time_points)
        l = self.lib
        l.MXGetLastError.restype = strptr
        l.MXPredCreatePartialOut.argtypes = [
            strptr,
            ptr,
            ct.c_int,
            ct.c_int,
            ct.c_int,
            uint,
            ct.POINTER(strptr),
            iptr,
            iptr,
            uint,
            ct.POINTER(strptr),
            ct.POINTER(ptr),
        ]
        l.MXPredSetInput.argtypes = [ptr, strptr, fptr, uint]
        l.MXPredForward.argtypes = [ptr]
        l.MXPredGetOutputShape.argtypes = [ptr, uint, ct.POINTER(iptr), iptr]
        l.MXPredGetOutput.argtypes = [ptr, uint, fptr, uint]
        l.MXPredFree.argtypes = [ptr]
        self.handle = ptr()
        sym = sources["ECGSurvNet-symbol.json"]
        params = sources["ECGSurvNet-0000.params"]
        self.check(
            l.MXPredCreatePartialOut(
                sym,
                params,
                len(params),
                1,
                0,
                1,
                (strptr * 1)(b"data"),
                (uint * 2)(0, 4),
                (uint * 4)(*self.shape),
                1,
                (strptr * 1)(b"final_pred"),
                ct.byref(self.handle),
            )
        )
        shp, nd = iptr(), uint()
        self.check(l.MXPredGetOutputShape(self.handle, 0, ct.byref(shp), ct.byref(nd)))
        if tuple(shp[i] for i in range(nd.value)) != (n, 1):
            raise RuntimeError("Unexpected risk output shape")

    def check(self, code):
        if code != 0:
            raise RuntimeError(self.lib.MXGetLastError().decode())

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.check(self.lib.MXPredFree(self.handle))

    def __call__(self, x):
        arr = np.ascontiguousarray(x, dtype=np.float32)
        if arr.shape != (self.shape[0], 12, self.shape[-1]) or not np.isfinite(arr).all():
            raise ValueError("Input shape or numeric range")
        out = np.empty(self.shape[0], dtype=np.float32)
        self.check(
            self.lib.MXPredSetInput(self.handle, b"data", arr.ctypes.data_as(fptr), arr.size)
        )
        self.check(self.lib.MXPredForward(self.handle))
        self.check(self.lib.MXPredGetOutput(self.handle, 0, out.ctypes.data_as(fptr), out.size))
        if not np.isfinite(out).all():
            raise FloatingPointError("Invalid output")
        return out


def prepared(x, mode):
    """R's Fortran-order (4096,12,1,N) is equivalent to a C-order (N,12,4096)."""
    if x.ndim != 3 or x.shape[1:] != (12, 4096):
        raise ValueError("Expected N x 12 x 4096")
    crop = x[:, :, 647:3447]
    if mode == "crop":
        return crop.copy()
    if mode == "local":
        return np.stack([np.resize(r, (12, 4096)) for r in crop])
    if mode == "published":
        return np.resize(crop, x.shape)
    raise ValueError(mode)


def example_inputs(n):
    rng = np.random.default_rng(20261230)
    # Smooth test patterns with different frequencies and amplitudes in each lead.
    t = np.arange(4096, dtype=np.float64) / 400

    def signals():
        a = rng.uniform(0.05, 0.8, (n, 12, 1))
        phi = rng.uniform(-np.pi, np.pi, (n, 12, 1))
        f = rng.uniform(0.7, 6.0, (n, 12, 1))
        return (
            a * (np.sin(2 * np.pi * f * t + phi) + 0.13 * np.cos(2 * np.pi * f * t * 4))
        ).astype(np.float32)

    a, b = signals(), signals()
    b[0] = a[0]
    return a, b


COHORTS = {
    "ptb": (21798, 2026123101),
    "shaoxing": (10219, 2026123102),
    "ningbo": (33241, 2026123103),
}


def provenance():
    slots = np.broadcast_to(np.arange(50, dtype=np.int16)[:, None, None], (50, 12, 4096))
    x = prepared(slots, "published")
    own = x == slots
    assert np.array_equal(own.sum((1, 2)), [33600, 18048, 2496] + 47 * [0])
    return own


def load_pair(path, n, start, seq):
    """Read a single 100-record window. Last incomplete window uses unscored context only."""
    from scipy.signal import resample_poly

    x = np.load(path, mmap_mode="r", allow_pickle=False)
    if x.shape != (n, 12, 5000) or x.dtype != np.float32:
        raise ValueError("Unexpected 500-Hz input")
    ix = (start + np.arange(100)) % n
    samples = x[ix].copy()
    del x
    if not np.isfinite(samples).all():
        raise ValueError("Unresolved missing values")
    resampled = resample_poly(samples, 4, 5, axis=-1)
    padded = np.pad(resampled, ((0, 0), (0, 0), (48, 48)))
    valid = np.arange(100) < seq
    return padded, valid


def paired(x, keep, rng, mask):
    """At each output slot, retain its own row and replace all 49 other rows.

    Projection is a copy of source positions, so the exact counterfactual equals
    the original projected value where the source is own, otherwise the donor.
    Each block represents 50 different composition counterfactuals, one per slot.
    """
    order = rng.permutation(100)
    for a, b in [(order[:50], order[50:]), (order[50:], order[:50])]:
        b = rng.permutation(b)
        x0 = x[a]
        x1 = x[b]
        orig = prepared(x0, "published")
        alternate = np.where(mask, orig, prepared(x1, "published"))
        yield orig, alternate, prepared(x0, "crop"), keep[a], x0, x1


def verify_geometry():
    # Check all 50 counterfactuals against literal replacement before projection.
    a, b = example_inputs(50)
    b[0] *= -1
    mask = provenance()
    y = np.where(mask, prepared(a, "published"), prepared(b, "published"))
    for i in range(50):
        z = b.copy()
        z[i] = a[i]
        assert np.array_equal(y[i], prepared(z, "published")[i])
        assert np.array_equal(prepared(z, "crop")[i], prepared(a, "crop")[i])


def native_pack(assets, x, batch=2):
    if len(x) % batch:
        raise ValueError("Reference batch does not divide sample")
    with Predictor(assets, batch, x.shape[-1]) as model:
        return np.concatenate([model(x[i : i + batch]) for i in range(0, len(x), batch)])


def synthetic(assets):
    out = []
    verify_geometry()
    with Predictor(assets, 1, 4096) as pre, Predictor(assets, 1, 2800) as fix:
        for n in (1, 2, 50):
            a, b = example_inputs(n)
            q, r = prepared(a, "published"), prepared(b, "published")
            p0, p1 = float(pre(q[:1])[0]), float(pre(r[:1])[0])
            v0, v1 = float(fix(prepared(a, "crop")[:1])[0]), float(fix(prepared(b, "crop")[:1])[0])
            assert v0 == v1
            if n == 1:
                assert p0 == p1
            out.append(
                dict(
                    n=n,
                    changed=float(np.mean(q[0] != r[0])),
                    orig=p0,
                    alt=p1,
                    delta=p1 - p0,
                    crop=v0,
                    crop_delta=v1 - v0,
                )
            )
    a, b = example_inputs(2)
    with Predictor(assets, 2, 4096) as pred:
        z0 = pred(prepared(a, "published"))
        z1 = pred(prepared(b, "published"))
    out.append(
        dict(
            native_forward_two=float(z0[0]),
            alternate=float(z1[0]),
            maxdelta_microbatch=float(max(abs(z0[0] - out[1]["orig"]), abs(z1[0] - out[1]["alt"]))),
        )
    )
    return out


def measures(base, changed):
    from scipy.stats import spearmanr

    u = base.astype("float64")
    v = changed.astype("float64")
    diff = np.abs(u - v)
    return dict(
        n=len(u),
        median_abs=float(np.median(diff)),
        p95_abs=float(np.quantile(diff, 0.95)),
        mean_abs=float(np.mean(diff)),
        rho=float(spearmanr(u, v).statistic),
    )


def replay(path, name, fn, limit=None, ref=None, progress=False):
    """Summaries only. Each test ECG appears once as a scored target."""
    import time

    n, seed = COHORTS[name]
    rng = np.random.Generator(np.random.PCG64(seed))
    offset = int(rng.integers(n))
    mask = provenance()
    blocks = []
    timer = time.monotonic()
    refdiff = []
    status = dict(control_geometry=True)
    for j in range((n + 99) // 100):
        if limit and j >= limit:
            break
        vals, valid = load_pair(path / (name + ".npy"), n, offset + 100 * j, min(100, n - 100 * j))
        for k, (orig, alt, crop, ok, x0, x1) in enumerate(paired(vals, valid, rng, mask)):
            if j == 0 and k == 0:
                for i in (0, 1, 2, 21, 49):
                    z = x1.copy()
                    z[i] = x0[i]
                    if not np.array_equal(prepared(z, "published")[i], alt[i]):
                        raise ValueError("Projection")
                    if not np.array_equal(prepared(z, "crop")[i], crop[i]):
                        raise ValueError("Counterfactual alignment")
            preds = np.asarray(fn(np.concatenate([orig, alt])), dtype=np.float64)
            if preds.shape != (100,) or not np.isfinite(preds).all():
                raise ValueError("Bad outputs")
            if j == 0 and k == 0 and ref is not None:
                subset = [0, 1, 2, 11, 23, 31, 41, 49, 50, 51, 52, 61, 73, 81, 91, 99]
                native = ref(np.concatenate([orig, alt])[subset])
                refdiff.extend(np.abs(native - preds[subset]))
            blocks.append(np.stack([np.arange(50), preds[:50], preds[50:]], axis=1)[ok])
        if progress and (j % 20 == 0 or j + 1 == (n + 99) // 100):
            print(name, j + 1, "blocks", round(time.monotonic() - timer, 1), "s", flush=True)
    group = np.concatenate(blocks)
    if not limit and len(group) != n:
        raise ValueError("Wrong denominator")
    for tag, ix in [
        ("all", group[:, 0] >= 0),
        ("own", group[:, 0] < 3),
        ("none", group[:, 0] >= 3),
        ("first", group[:, 0] == 0),
    ]:
        if np.sum(ix) >= 2:
            status[tag] = measures(group[ix, 1], group[ix, 2])
    if refdiff:
        status["native_comparison"] = dict(
            n=len(refdiff),
            max_difference=float(max(refdiff)),
            mean_difference=float(np.mean(refdiff)),
        )
    return status
''',
    'validation/baseline.py': r'''"""Re-create the archived deployment arms only. Never change the original signals or group boundaries."""

from reference_sets import FrozenPair, audit, get, here, inputs, json, np, read, save, store


def main():
    qc = get("qc_all.pkl")
    assert len(qc) == 27820 and all(
        v[0] in ("ok", "flat", "rail", "missing", "lead_error", "physical") for v in qc.values()
    )
    assert json.loads((store / "verified_all.json").read_text("ascii")) == {
        ".hea": 27820,
        ".dat": 27820,
    }
    checks = json.loads(
        (here.parent / "cohort" / "models" / "synthetic_check.json").read_text("utf8")
    )
    assert (
        checks["repeats_identical"]
        and max(checks["heartwise_probability_max_abs"], checks["mini_probability_max_abs"])
        < 1.0e-6
    )
    pair = FrozenPair("cpu", threads=4)
    for nm, expected in [("main", 5549), ("additional", 21681)]:
        kk, t, ok, w = inputs(nm)
        assert len(kk) == expected and all(qc[k][0] == "ok" for k in kk)
        for arm, n in [("sl", 10000), ("small", 256), ("single", 1), ("mini", None)]:
            fname = nm + "_" + arm + ".pkl"
            if (store / fname).exists():
                continue
            audit(("start", nm, arm))
            if n is None:
                dig = inputs(nm, "adc")[3]
                scores = pair.mini(dig, t, eligible=ok, step=32)
                assert np.array_equal(np.isfinite(scores["p"]), ok)
                gap = np.abs(scores["wave"] + scores["tab"] + scores["bias"] - scores["logit"])
                assert np.nanmax(gap) < 0.0001
                item = (
                    {k: {f: float(a[i]) for f, a in scores.items()} for i, k in enumerate(kk)},
                    float(np.nanmax(gap)),
                )
            else:
                configlist = []
                p = pair.heartwise(
                    w,
                    batch=n,
                    step=32,
                    subjects=[k[0] for k in kk],
                    seed=20261228,
                    audit=configlist,
                    workers=3 if n == 1 else 1,
                    fast_singletons=n == 1,
                )
                item = ({k: float(p[i]) for i, k in enumerate(kk)}, configlist)
            save(fname, item)
    k, _, z, y = read()
    assert np.sum((z["sl"] >= 0.197) != (z["single"] >= 0.197)) == 1808 and (y >= 0).sum() == 24334


if __name__ == "__main__":
    main()
''',
    'validation/check_fixed.py': r'''"""Small CPU acceptance test for the fixed SL reference. Synthetic signals only."""

from reference_sets import json, mode_masks, np, sp, summarise
from models.frozen import FrozenPair


def freeze(calibration):
    sp._check(calibration)
    return summarise([(calibration, np.arange(len(calibration)))])


def process(mv, config):
    sp._check(mv)
    u = sp._mv(mv, np.arange(len(mv)))
    return sp._flatten(sp._scaled(u, np.float32(config["scale"])), mode_masks(config))


def compare(pair, config, b):
    with pair.torch.inference_mode():
        v = process(b, config)
        solo = np.concatenate([process(row[None], config) for row in b])
        assert np.array_equal(v, solo)
        batch = pair._sl_forward(v).astype(float)
        single = np.concatenate([pair._sl_forward(row[None]) for row in solo]).astype(float)
        assert np.isfinite(batch + single).all()
        return int(np.sum((batch >= 0.197) != (single >= 0.197))), float(
            np.max(abs(batch - single))
        )


if __name__ == "__main__":
    rng = np.random.default_rng(13531)

    def make(n):
        x = rng.normal(size=(n, 12, 5000)) * 0.1
        x += 0.03 * np.sin(2 * np.pi * 60 * np.arange(5000) / 500)
        return x.astype("float32")

    config = freeze(make(50))
    model = FrozenPair("cpu", threads=2)
    test = make(12)
    cfg = json.loads(json.dumps(config))
    z = process(test, cfg)
    for v in [test, test[::-1].copy(), np.concatenate((test, make(4) * 2))]:
        new = process(v, cfg)
        idx = np.arange(12)[::-1] if len(v) == 12 and v is not test else np.arange(12)
        assert np.array_equal(z, new[idx])
        f, g = compare(model, cfg, v)
        print("synthetic count, flips, largest absolute score difference", len(v), f, g)
        assert not f
''',
    'validation/download_gpu.py': r'''import requests, hashlib, threading, concurrent.futures as cf, time, zipfile
from pathlib import Path

u = "https://download-r2.pytorch.org/whl/cu124/torch-2.6.0%2Bcu124-cp313-cp313-win_amd64.whl"
h = "519330eef09534acad8110b6f423d2fe58c1d8e9ada999ed077a637a0021f908"
size = 2532308219
dir = Path("parts")
dir.mkdir(exist_ok=True)
bs = 4 * 1024 * 1024
tls = threading.local()


def get(i):
    if not hasattr(tls, "s"):
        tls.s = requests.Session()
    dst = dir / str(i)
    a = i * bs
    b = min(a + bs, size) - 1
    if dst.exists() and dst.stat().st_size == b + 1 - a:
        return
    for k in range(14):
        try:
            url = u if k % 2 == 0 else u + "?part=" + str(i)
            r = tls.s.get(url, headers={"Range": f"bytes={a}-{b}"}, timeout=(20, 100))
            if (
                r.status_code == 206
                and r.headers["Content-Range"] == f"bytes {a}-{b}/{size}"
                and len(r.content) == b + 1 - a
            ):
                dst.write_bytes(r.content)
                return
        except requests.RequestException:
            pass
        time.sleep(k + 1)
    raise ValueError(i)


num = (size + bs - 1) // bs
with cf.ThreadPoolExecutor(6) as pool:
    for i, _ in enumerate(pool.map(get, range(num)), 1):
        if i % 20 == 0:
            print(i, num, flush=True)
path = Path("torch-2.6.0+cu124-cp313-cp313-win_amd64.whl")
with path.open("wb") as f:
    for i in range(num):
        f.write((dir / str(i)).read_bytes())
assert hashlib.file_digest(path.open("rb"), "sha256").hexdigest() == h
with zipfile.ZipFile(path) as z:
    z.extractall("gpu")
print("verified")
''',
    'validation/duplicate_check.py': r'''"""Aggregate process report for all external 500 Hz ECGs."""

from full_fetch import CH, ROOT, sha, zipfile
from pathlib import Path
import json
from full_qc import bounds, parse, decode, np, get_hosted
from collections import Counter


def verify_exclusions():
    # Independently revisit only the records not in the released matrices.
    keys = {}
    for src in ["shaoxing", "ptb", "ningbo"]:
        pairs = [
            row.split() for row in (ROOT / (src + "_keys.txt")).read_text("ascii").splitlines()
        ]
        keys[src] = tuple(map(set, zip(*pairs)))
    counts = Counter()
    kind, items, index, cross = bounds("ningbo")
    held = set(np.load(ROOT / "ningbo_record.npy").tolist())
    ix, heads, sample = cross
    with zipfile.ZipFile(ROOT / "china.zip") as z:
        entries = {a.filename.split("/", 1)[-1]: a for a in z.infolist() if not a.is_dir()}
        for s in sorted(items, key=lambda k: entries[items[k][0][1]].header_offset):
            if int(s[2:]) in held:
                continue
            (hp, fp), _, _ = items[s]
            h, v = z.read(entries[hp]), z.read(entries[fp])
            assert sha(h) == index[hp] and sha(v) == index[fp]
            try:
                y, why = decode(v, parse(h, s, kind), kind, False)
            except (AssertionError, ValueError, IndexError, UnicodeError):
                if s not in heads:
                    continue
                h = get_hosted(CH, "challenge-2021", heads[s], ix[heads[s]]).read_bytes()
                y, why = decode(v, parse(h, s, kind), kind, False)
            if why != "ok":
                continue
            a, b = sha(y.tobytes()), sha(y[:, ::2].tobytes())
            hits = [src for src, pair in keys.items() if a in pair[0] or b in pair[1]]
            assert len(hits) == 1
            prior = hits[0]
            counts[prior] += 1
            counts["full" if a in keys[prior][0] else "half_only"] += 1
    return counts


if __name__ == "__main__":
    counts = verify_exclusions()
    assert counts["shaoxing"] == 71
    print(dict(counts))
''',
    'validation/engine.py': r'''"""Unchanged TorchScript SL network. Exact per-record invocation using CUDA Graphs."""

from public_signals import (
    audit,
    chunks,
    config,
    d,
    dump,
    fname as fname,
    here,
    memmap,
    mode_masks,
    names,
    np,
    os,
    path,
    pub,
    sp,
    sys,
    time,
    write,
)
import io
from models.prepare import checked_bytes

if (here / "gpu").exists():
    sys.path.insert(0, str(here / "gpu"))
os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
os.environ["NVIDIA_TF32_OVERRIDE"] = "0"


def model(torch, device):
    return torch.jit.load(io.BytesIO(checked_bytes("sl.pt")), map_location=device).eval()


class Engine:
    def __init__(self):
        import torch

        self.t = torch
        torch.set_num_threads(2)
        torch.backends.cudnn.allow_tf32 = False
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
        self.net = model(torch, "cuda")
        self.graphs = {}
        self.use = os.getenv("PLAIN") != "1"
        self.ready = False
        audit(("cuda", torch.__version__, torch.cuda.get_device_name()))

    def direct(self, x):
        return self.t.sigmoid(self.net(x * (1 / 0.0048))[:, 0])

    def graph(self, b):
        t = self.t
        x = t.zeros((b, 12, 2500), device="cuda")
        stream = t.cuda.Stream()
        stream.wait_stream(t.cuda.current_stream())
        with t.cuda.stream(stream):
            for j in range(9):
                self.direct(x)
        t.cuda.current_stream().wait_stream(stream)
        g = t.cuda.CUDAGraph()
        with t.cuda.graph(g):
            y = self.direct(x)
        self.graphs[b] = (g, x, y)

    def run(self, x, both=True):
        t = self.t
        with t.inference_mode():
            z = t.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).to("cuda")
            b = len(z)
            if b == 32 and self.use:
                if b not in self.graphs:
                    self.graph(b)
                g, inp, y = self.graphs[b]
                inp.copy_(z)
                g.replay()
                batched = y.clone()
            else:
                batched = self.direct(z)
            if both:
                if self.use:
                    if 1 not in self.graphs:
                        self.graph(1)
                    g, inp, y = self.graphs[1]
                    out = t.empty(b, device="cuda")
                    for i in range(b):
                        inp.copy_(z[i : i + 1])
                        g.replay()
                        out[i : i + 1].copy_(y)
                else:
                    out = t.cat([self.direct(v[None]) for v in z])
                ans = t.stack((batched, out), 1).cpu().numpy()
            else:
                ans = batched.cpu().numpy()
        assert np.isfinite(ans).all()
        return ans

    def check(self):
        z = np.random.default_rng(20261230).normal(size=(32, 12, 2500)).astype("float32") * 0.1
        a = self.run(z)
        use = self.use
        self.use = False
        b = self.run(z)
        self.use = use
        assert np.max(abs(a - b)) < 1e-6 and np.max(abs(a[:, 0] - a[:, 1])) < 2e-5
        audit(("graph-check", float(np.max(abs(a - b)))))
        self.ready = True

    def validate(self):
        if not self.ready:
            self.check()
        # Cross-backend validation on the first 512 held-out MIMIC inputs.
        cfg = config("ref_mimic")
        x = memmap("mimic")
        ix = memmap("mimic_hold")[:512]
        vals = []
        for j in chunks(ix):
            clean = locked(sp._mv(x, j), cfg)
            vals.append(self.run(clean))
        p = np.concatenate(vals)
        previous = memmap("mimic_local")[ix]
        mx = float(np.max(abs(p - previous)))
        n = int(((p.astype(float) >= 0.197) != (previous >= 0.197)).sum())
        audit(("frozen comparison", mx, n))
        assert mx < 2e-5
        write("gpu_check", dict(mx=mx, different=n, n=len(ix), torch=str(self.t.__version__)))


def locked(v, cfg):
    return sp._flatten(sp._scaled(v, np.float32(cfg["scale"])), mode_masks(cfg))


def load_chunks(x, j, mode):
    if mode == "mimic":
        return sp._mv(x, j)
    return np.asarray(x[j])


def pair(v, cfg, net):
    y = locked(v, cfg)
    # Explicitly recompute each record alone, including FFT and reconstruction.
    solo = np.concatenate([locked(r[None], cfg) for r in v])
    assert np.array_equal(solo, y)
    return net.run(y)


def persist(tag, n, column):
    p = path(tag)
    tmp = p.with_suffix(".partial")
    shape = (n, column)
    saved = d / (tag + "_step.txt")
    resume = tmp.exists() and saved.exists()
    a = np.lib.format.open_memmap(tmp, mode="r+" if resume else "w+", dtype="float32", shape=shape)
    if a.shape != shape:
        raise ValueError("cache dimensions")
    start = int(saved.read_text()) if resume else 0
    return a, start, saved, tmp, p


def track(a, step, done, label):
    if done % 2048 == 0 or done == len(a):
        a.flush()
        step.write_text(str(done))
        audit((label, done, len(a)))


def transfer(net, src, dst):
    assert src in names and dst in names
    tag = "matrix_" + dst + "_" + src
    cfg = config("ref_" + src)
    held = memmap(dst + "_hold")
    if not path(tag).exists():
        if dst == "mimic":
            x = memmap(dst)
            order = held
        else:
            x = pub(dst)
            idx = memmap(dst + "_order")
            order = np.flatnonzero(np.isin(idx, held))
        assert len(held) == len(order)
        a, start, step, tmp, p = persist("partial_" + tag, len(order), 2)
        for s in range(start, len(order), 32):
            j = order[s : s + 32]
            v = load_chunks(x, j, dst)
            a[s : s + len(j)] = pair(v, cfg, net)
            track(a, step, s + len(j), tag)
        vals = a.copy()
        del a
        if dst != "mimic":
            j = np.argsort(idx[order])
            assert np.array_equal(idx[order][j], held)
            vals = vals[j]
        dump(tag, vals)
        tmp.unlink()
    q = memmap(tag)
    if dst == src == "mimic":
        prev = memmap("mimic_local")[held]
        same = np.sum((prev >= 0.197) != (q.astype(float) >= 0.197), axis=0)
        assert np.max(abs(prev - q)) < 2e-5
        write("gpu_full", dict(mx=float(np.max(abs(prev - q))), disagreements=same, n=len(q)))
    if dst == "mimic" and src != "mimic":
        dump("mimic_" + src, q[:, 1])
    audit(
        (
            tag,
            "done",
            len(q),
            "flips",
            int(np.sum((q[:, 0].astype(float) >= 0.197) != (q[:, 1].astype(float) >= 0.197))),
        )
    )


def original(net, nm):
    if path(nm + "_orig").exists():
        return
    x = pub(nm)
    w = pub(nm, "single")
    idx = memmap(nm + "_order")
    z = np.zeros((len(x), 4), np.float32)
    for k, limit in enumerate([10000, 256]):
        s = 0
        for cfg in config("batch_" + nm + str(limit)):
            end = s + cfg["n"]
            for a in range(s, end, 32):
                j = slice(a, min(a + 32, end))
                z[j, k] = net.run(locked(x[j], cfg), False)
            s = end
        assert s == len(x)
        audit((nm, "batch", limit, s))
    for a in range(0, len(x), 32):
        j = slice(a, a + 32)
        z[j, 2:] = net.run(w[j].copy())
        if a % 2048 == 0:
            audit((nm, "single", a))
    assert np.isfinite(z).all() and np.max(abs(z[:, 2] - z[:, 3])) < 2e-5
    dump(nm + "_orig", z[np.argsort(idx)][:, [0, 1, 3]])
    dump(nm + "_num", z[np.argsort(idx)][:, [2, 3]])
    audit(
        (
            nm,
            "orig n",
            len(x),
            "cross",
            np.sum((z[:, 0].astype(float) >= 0.197) != (z[:, 3].astype(float) >= 0.197)),
        )
    )


if __name__ == "__main__":
    e = Engine()
    e.check()
    if "test" in sys.argv:
        e.validate()
        x = np.random.default_rng(1).normal(size=(32, 12, 2500)).astype("float32")
        for b in (True, False):
            t = time.time()
            for j in range(50):
                e.run(x, b)
            audit(("ms each", b, round(1000 * (time.time() - t) / 1600, 3)))
''',
    'validation/execute.py': r'''"""Incremental execution of all 16 source-test combinations and reference pool sizes."""

from engine import (
    Engine,
    audit,
    config,
    d,
    fname,
    locked,
    memmap,
    names,
    original,
    path,
    persist,
    sp,
    sys,
    time,
    track,
    transfer,
)


def curve(net, name):
    tag = "curve_" + name
    if path(tag).exists():
        return
    cfg = config("curvecfg_" + name)
    configs = [c for n in cfg.values() for c in n["draws"]]
    evalix = memmap("curve_test")
    assert len(evalix) == 22441 and len(configs) == 16
    a, start, step, tmp, p = persist(tag, len(evalix), len(configs))
    x = memmap("mimic")
    for s in range(start, len(a), 32):
        j = evalix[s : s + 32]
        v = sp._mv(x, j)
        for l, conf in enumerate(configs):
            clean = locked(v, conf)
            a[s : s + len(j), l] = net.run(clean, False)
        track(a, step, s + len(j), tag)
    del a
    tmp.replace(p)


def ready(q):
    return (d / (q + ".json")).exists()


def pending(net):
    # Processes one complete self-contained job at a time.
    for name in names:
        if (
            name != "mimic"
            and fname(name, "single").exists()
            and ready("batch_" + name + "256")
            and not path(name + "_orig").exists()
        ):
            original(net, name)
            return True
    for dst in names:
        if dst != "mimic" and not (fname(dst, "raw").exists() and ready("ref_" + dst)):
            continue
        for src in names:
            if ready("ref_" + src) and not path("matrix_" + dst + "_" + src).exists():
                transfer(net, src, dst)
                return True
    for name in names:
        if ready("curvecfg_" + name) and not path("curve_" + name).exists():
            from gpu_curve import run_curve

            run_curve(net, name)
            return True
    return False


def all_done():
    return all(
        path("matrix_" + dst + "_" + src).exists() for src in names for dst in names
    ) and all(path("curve_" + n).exists() and path(n + "_orig").exists() for n in names)


if __name__ == "__main__":
    e = Engine()
    e.validate()
    while not all_done():
        if not pending(e):
            if "--wait" not in sys.argv:
                break
            time.sleep(30)
    audit(("complete", all_done()))
''',
    'validation/full_blocks.py': r'''"""Bounded-memory view of a range-downloaded official ZIP before final concatenation."""

from full_fetch import ARCHIVES, Path, ROOT, zipfile


class Parts:
    def __init__(self, name):
        self.size = ARCHIVES[name][1]
        self.block = 4 * 1024 * 1024
        self.folder = ROOT / (name + "_parts")
        self.pos = 0
        self.ix = -1
        self.body = None

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        base = (0, self.pos, self.size)[whence]
        if base + offset < 0:
            raise OSError("Negative position")
        self.pos = base + offset
        return self.pos

    def tell(self):
        return self.pos

    def read(self, amt=-1):
        size = min(self.size - self.pos, amt) if amt >= 0 else self.size - self.pos
        out = []
        while size > 0:
            i, j = divmod(self.pos, self.block)
            if self.ix != i:
                p = self.folder / (str(i * self.block) + ".block")
                if not p.exists():
                    raise FileNotFoundError("Wait for public archive segment " + str(i))
                body = p.read_bytes()
                assert len(body) == min(self.block, self.size - i * self.block)
                self.body = body
                self.ix = i
            n = min(size, len(self.body) - j)
            out.append(self.body[j : j + n])
            size -= n
            self.pos += n
        return b"".join(out)


if __name__ == "__main__":
    for name in ["china", "ptb"]:
        try:
            with zipfile.ZipFile(Parts(name)) as z:
                print(name, len(z.infolist()))
                if name == "china":
                    from full_challenge import challenge

                    ids = {Path(j).stem for j in challenge("shaoxing") if j.endswith(".mat")}
                    segments = {
                        i // 4194304
                        for v in z.infolist()
                        if Path(v.filename).stem in ids
                        for i in (v.header_offset, v.header_offset + v.compress_size + 300)
                    }
                    print(
                        "needed",
                        len(segments),
                        min(segments),
                        max(segments),
                        sorted(segments)[-12:],
                    )
        except FileNotFoundError as e:
            print(name, e)
''',
    'validation/full_challenge.py': r'''"""Length and SHA256 validation before any local decoding, with restart support."""

from full_fetch import (
    CH,
    PTB,
    Path as Path,
    ROOT as ROOT,
    ThreadPoolExecutor,
    as_completed,
    client,
    re,
    report,
    requests,
    sha,
    time,
    urlsplit,
    zipfile as zipfile,
)


def get_hosted(root, db, path, expected):
    dest = root / path
    if dest.is_file():
        if sha(dest.read_bytes()) != expected:
            raise RuntimeError("Existing SHA256 mismatch; review prior dataset")
        return dest
    assert re.fullmatch(
        r"(?:SHA256SUMS\.txt|ptbxl_database\.csv|training/(?:chapman_shaoxing|ningbo)/g\d+/[A-Za-z0-9_-]+\.(?:mat|hea))",
        path,
    )
    dest.parent.mkdir(exist_ok=True, parents=True)
    for attempt in range(10):
        try:
            uri = "https://physionet.org/files/" + db + "/1.0.3/" + path
            r = client().get(
                uri, timeout=(15, 120 if path.endswith("txt") else 32), allow_redirects=False
            )
            if r.is_redirect:
                uri = r.headers["Location"]
                if urlsplit(uri).scheme != "https" or urlsplit(uri).hostname not in [
                    "physionet-open.s3.amazonaws.com",
                    "physionet-open.s3.us-east-1.amazonaws.com",
                ]:
                    raise ValueError("Invalid public endpoint")
                r = client().get(uri, timeout=(15, 120), allow_redirects=False)
            if r.status_code in [429, 503]:
                time.sleep(45)
            if r.status_code != 200 or sha(r.content) != expected:
                raise ValueError("HTTP response or SHA256 mismatch")
            tmp = dest.with_suffix(dest.suffix + ".part")
            tmp.write_bytes(r.content)
            tmp.replace(dest)
            return dest
        except (requests.RequestException, ValueError):
            if attempt == 9:
                raise RuntimeError("Retrieval error: run again to resume") from None
            time.sleep(min(45, 2**attempt))


def manifest(ptb=False):
    root = PTB if ptb else CH
    db = "ptb-xl" if ptb else "challenge-2021"
    h = (
        "b7224b92b341511ec3ceb13dc6652079b2c36a06504bcb49506f157f51dc695d"
        if ptb
        else "f29c2609343c38734f3a3d62be4a9052ca56a9e560e7ad2efc2118563fca2473"
    )
    f = get_hosted(root, db, "SHA256SUMS.txt", h)
    return {
        path.lstrip("/* ."): sha
        for sha, path in (j.split(maxsplit=1) for j in f.read_text("utf8").splitlines() if j)
    }


def challenge(name):
    tag = {"shaoxing": "chapman_shaoxing", "ningbo": "ningbo"}[name]
    index = {
        f: h
        for f, h in manifest().items()
        if f.startswith("training/" + tag + "/") and f.endswith((".mat", ".hea"))
    }
    n = 10247 if name == "shaoxing" else 34905
    assert (sum(k.endswith(".mat") for k in index), len(index)) == (n, 2 * n)
    return index


def run(name, workers, ext):
    index = challenge(name)
    items = sorted(
        [f for f in index if (ext == "both" or f.endswith("." + ext)) and not (CH / f).exists()]
    )
    report(name, ext, "pending", len(items))

    def get(f):
        get_hosted(CH, "challenge-2021", f, index[f])

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for j, f in enumerate(as_completed([pool.submit(get, f) for f in items]), 1):
            f.result()
            if j == 10 or j == 100 or j % 500 == 0:
                report(name, ext, j, len(items))
    report(name, ext, "fetched")


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--source", default="both", choices=["shaoxing", "ningbo", "both"])
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--type", default="both", choices=["hea", "mat", "both"])
    args = p.parse_args()
    for n in ("shaoxing", "ningbo") if args.source == "both" else [args.source]:
        run(n, args.workers, args.type)
''',
    'validation/full_cross.py': r'''"""Match the two official Chinese public releases without using any clinical labels."""

from full_challenge import (
    CH,
    PTB as PTB,
    Path,
    ROOT,
    ThreadPoolExecutor,
    as_completed,
    challenge,
    get_hosted,
    manifest as manifest,
    re as re,
    report,
    requests,
    sha,
    time as time,
    zipfile as zipfile,
)


def ecg_manifest():
    file = ROOT / "ecg_manifest.txt"
    target = "dfad0c26a276ce7e450e5002051f4c749304552d9add4d592928bbdcb6e4f31c"
    if not file.is_file():
        r = requests.get(
            "https://physionet.org/files/ecg-arrhythmia/1.0.0/SHA256SUMS.txt", timeout=(15, 150)
        )
        assert r.status_code == 200 and sha(r.content) == target
        file.write_bytes(r.content)
    assert sha(file.read_bytes()) == target
    items = {}
    for row in file.read_text("utf8").splitlines():
        h, name = row.split(maxsplit=1)
        name = name.lstrip("/* .")
        if name.endswith((".mat", ".hea")):
            assert Path(name).name not in items
            items[Path(name).name] = (name, h)
    assert len(items) == 90304
    return items


def fields(name):
    index = challenge(name)
    x = ecg_manifest()
    mats = {Path(f).stem: f for f in index if f.endswith(".mat")}
    stems = {Path(f).stem: f for f in index if f.endswith(".hea")}
    assert all(index[f] == x[k + ".mat"][1] for k, f in mats.items())
    assert len(set(mats) - set(stems)) == int(name == "ningbo")
    already = sorted(mats, key=lambda k: sha(("technical-p3|" + k).encode()))[:1000]
    # Preserve the original byte prefix used to order technical controls.
    extras = sorted(
        set(mats).intersection(stems).difference(already),
        key=lambda k: sha((bytes.fromhex("7068617365342d636865636b7c") + k.encode())),
    )[:128]
    return index, mats, stems, already + extras, x


def run(name):
    index, _, heads, check, _ = fields(name)
    with ThreadPoolExecutor(4) as pool:
        for f in as_completed(
            [
                pool.submit(get_hosted, CH, "challenge-2021", heads[k], index[heads[k]])
                for k in check
            ]
        ):
            f.result()
    report("header subsample verified", name, len(check))


if __name__ == "__main__":
    for n in ["shaoxing", "ningbo"]:
        run(n)
''',
    'validation/full_fetch.py': r'''"""Verified public sources for the four-source deployment audit, without labels.

Wagner et al., PTB-XL, 1.0.3, doi:10.13026/kfzx-aw45.
Reyna et al., PhysioNet Challenge 2021, 1.0.3, doi:10.13026/34va-7q14.
Both published under CC BY 4.0. Only waveforms from selected databases are used.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests, hashlib, re, time, os, sys, threading, zipfile
from urllib.parse import urlsplit

BASE = Path(os.environ["MIMIC_ROOT"])
ROOT = BASE / "validation_results"
ROOT.mkdir(exist_ok=True, parents=True)
PTB = BASE / "PTB-XL-1.0.3-replay"
CH = BASE / "Challenge2021-replay"
ARCHIVES = {
    "china": (
        "https://physionet-open.s3.amazonaws.com/ecg-arrhythmia/ecg-arrhythmia-1.0.0.zip",
        2498709074,
    ),
    "ptb": ("https://physionet-open.s3.amazonaws.com/ptb-xl/ptb-xl-1.0.3.zip", 1839504686),
}
tls = threading.local()


def client():
    if not hasattr(tls, "c"):
        tls.c = requests.Session()
    return tls.c


def sha(b):
    return hashlib.sha256(b).hexdigest()


def report(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def fetch_segment(args):
    name, u, start, end, total, path = args
    if path.is_file() and path.stat().st_size == end - start + 1:
        return
    for attempt in range(10):
        try:
            with client().get(
                u,
                headers={"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"},
                timeout=(10, 90),
                stream=True,
                allow_redirects=False,
            ) as r:
                if (
                    r.status_code != 206
                    or r.headers.get("Content-Range") != f"bytes {start}-{end}/{total}"
                ):
                    raise ValueError("Invalid range")
                dest = path.with_suffix(".part")
                with dest.open("wb") as f:
                    for bl in r.iter_content(65536):
                        f.write(bl)
                if dest.stat().st_size != end - start + 1:
                    raise ValueError("Invalid response length")
                dest.replace(path)
                return
        except (requests.RequestException, ValueError) as e:
            if attempt == 9:
                raise RuntimeError("Public range retrieval failed") from None
            if attempt >= 2:
                report(name, "retry", attempt, type(e).__name__)
            time.sleep(min(16, 2**attempt))


def download(name, workers=5):
    u, total = ARCHIVES[name]
    dest = ROOT / (name + ".zip")
    if dest.exists():
        assert dest.stat().st_size == total
        return dest
    fold = ROOT / (name + "_parts")
    fold.mkdir(exist_ok=True)
    step = 4 * 1024 * 1024
    tasks = [
        (name, u, i, min(i + step, total) - 1, total, fold / f"{i}.block")
        for i in range(0, total, step)
    ]
    t = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for j, fut in enumerate(as_completed([pool.submit(fetch_segment, a) for a in tasks]), 1):
            fut.result()
            if j <= 3 or j % 10 == 0:
                report(name, j, len(tasks), round(time.time() - t))
    with dest.with_suffix(".tmp").open("wb") as f:
        for a in tasks:
            f.write(a[-1].read_bytes())
    assert dest.with_suffix(".tmp").stat().st_size == total
    dest.with_suffix(".tmp").replace(dest)
    report(name, "transfer complete", total)
    return dest


if __name__ == "__main__":
    download(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5)
''',
    'validation/full_qc.py': r'''"""Source-complete external ECG QC. No score, model or diagnosis is read.

All libraries are 12-lead, 500 Hz and 10 s; convert the *header* baseline and gain to mV.
Use the PTB-XL 1.0.3 records500 directory only. Site attribution for the China release
follows Challenge 2021 release 1.0.3 matched by waveform basename and SHA256. The raw signals
and same-name technical headers come from ecg-arrhythmia 1.0.0, Zheng et al. (2022),
doi:10.13026/wgex-er52, CC BY 4.0. This is a second release of the same data.
"""

from full_cross import (
    CH,
    PTB,
    Path,
    ROOT,
    fields,
    get_hosted,
    manifest,
    re,
    report,
    sha,
    time,
    zipfile,
)
from full_blocks import Parts
import numpy as np, struct, csv, io, json, shutil, argparse
from collections import Counter
from scipy.io import loadmat

LEADS = "I II III AVR AVL AVF V1 V2 V3 V4 V5 V6".split()
GAIN = re.compile(r"([0-9]+(?:\.[0-9]*)?)(?:\((-?\d+)\))?/mV")


def parse(h, identity, kind):
    lines = [
        line.split() for line in h.split(b"#", 1)[0].decode("ascii").splitlines() if line.strip()
    ]
    assert lines[0][0] == identity and len(lines) == 13
    assert (int(lines[0][1]), float(lines[0][2]), int(lines[0][3])) == (12, 500.0, 5000)
    lt = []
    g = []
    z = []
    start = []
    cs = []
    for line in lines[1:]:
        assert (
            len(line) == 9
            and line[0] == identity + "." + kind
            and line[1] in ({"16+24", "16x1+24"} if kind == "mat" else {"16"})
        )
        assert int(line[3]) == 16
        gg = GAIN.fullmatch(line[2])
        assert gg and float(gg[1]) > 0
        g.append(float(gg[1]))
        z.append(int(gg[2] or line[4]))
        lt.append(line[-1].upper())
        start.append(int(line[5]))
        cs.append(int(line[6]) % 65536)
    assert sorted(lt) == sorted(LEADS)
    return lt, g, z, start, cs


def decode(x, header, kind, oracle):
    names, g, z, start, cs = header
    if kind == "mat":
        assert x[:24] == struct.pack("<5i", 30, 12, 5000, 0, 4) + b"val\0" and len(x) == 120024
        arr = np.frombuffer(x, dtype="<i2", offset=24).reshape(5000, 12).T
        if oracle:
            assert np.array_equal(arr, loadmat(io.BytesIO(x), variable_names=["val"])["val"])
    else:
        assert len(x) == 120000
        arr = np.frombuffer(x, dtype="<i2").reshape(5000, 12).T
    assert np.array_equal(arr[:, 0], start) and np.array_equal(
        arr.sum(axis=1, dtype=np.int64) % 65536, cs
    )
    order = [names.index(k) for k in LEADS]
    lo = arr.min(axis=1)
    hi = arr.max(axis=1)
    if lo.min() == -32768:
        return None, "missing"
    if hi.max() == 32767 or lo.min() == -32767:
        return None, "rail"
    if (lo == hi).any():
        return None, "flat"
    mv = (arr.astype("float64") - np.asarray(z)[:, None]) / np.asarray(g)[:, None]
    mv = np.ascontiguousarray(mv[order], dtype="<f4")
    if not np.isfinite(mv).all():
        return None, "invalid_physical"
    if np.any(np.ptp(mv[:, ::2], axis=1) == 0):
        return None, "flat_at_250"
    return mv, "ok"


def bounds(name):
    if name == "ptb":
        index = manifest(True)
        matched = {}
        kind = "dat"
        cross = None
        vname = "ptbxl_database.csv"
        path = get_hosted(PTB, "ptb-xl", vname, index[vname])
        with path.open("rt", encoding="utf-8-sig", newline="") as h:
            for row in csv.DictReader(h):
                fn = row["filename_hr"]
                assert re.fullmatch(r"records500/\d{5}/\d{5}_hr", fn)
                s = Path(fn).name
                pid = float(row["patient_id"])
                assert s not in matched and pid.is_integer() and pid > 0
                matched[s] = ([fn + ".hea", fn + ".dat"], int(pid), row["device"])
        assert len(matched) == 21799 and len(set(v[1] for v in matched.values())) == 18869
        assert len([f for f in index if f.startswith("records500/") and f.endswith(".dat")]) == len(
            matched
        )
        return kind, matched, index, cross
    ix, mats, heads, check, x = fields(name)
    kind = "mat"
    matched = {}
    for s, f in mats.items():
        assert ix[f] == x[s + ".mat"][1] and re.fullmatch("JS[0-9]+", s)
        matched[s] = ([x[s + ".hea"][0], x[s + ".mat"][0]], int(s[2:]), "")
    assert len({v[1] for v in matched.values()}) == len(matched)
    return kind, matched, {s: h for s, h in x.values()}, (ix, heads, set(check))


def prior_keys(name):
    if name == "shaoxing":
        return set(), set()
    keys = [set(), set()]
    for prior in ["shaoxing"] if name == "ptb" else ["shaoxing", "ptb"]:
        p = ROOT / (prior + "_keys.txt")
        if not p.exists():
            raise RuntimeError("Process shaoxing then ptb then ningbo for ordered duplicate checks")
        for pair in p.read_text("ascii").splitlines():
            for k, v in zip(keys, pair.split(), strict=True):
                k.add(v)
    return keys


def header(out, n):
    np.lib.format.write_array_header_2_0(
        out, dict(descr="<f4", fortran_order=False, shape=(n, 12, 5000))
    )


def save_vector(name, x):
    with (ROOT / (name + ".pending")).open("wb") as f:
        np.save(f, x, allow_pickle=False)
    (ROOT / (name + ".pending")).replace(ROOT / (name + ".npy"))


def run(name):
    target = ROOT / (name + ".npy")
    if target.exists():
        qc = json.loads((ROOT / (name + "_qc.json")).read_text("utf8"))
        assert len(np.load(target, mmap_mode="r")) == qc["kept"]
        report(name, "validated existing output", qc["kept"])
        return
    kind, items, index, cross = bounds(name)
    previous = prior_keys(name)
    seen = [set(), set()]
    expected = len(items)
    archive = ROOT / ("ptb.zip" if name == "ptb" else "china.zip")
    if not archive.is_file():
        archive = Parts("ptb" if name == "ptb" else "china")
    temp = ROOT / (name + ".pending")
    rec = []
    ids = []
    devices = []
    id_map = {n: j for j, n in enumerate(sorted(set(v[2] for v in items.values())))}
    summary = Counter()
    bad = Counter()
    units = Counter()
    hashes = []
    with zipfile.ZipFile(archive) as z, temp.open("wb") as out:
        header(out, expected)
        prefix = out.tell()
        m = {}
        for info in z.infolist():
            if info.is_dir():
                continue
            rel = info.filename.split("/", 1)[-1]
            if rel in index:
                assert rel not in m
                m[rel] = info
        assert all(fn in m for info in items.values() for fn in info[0])

        def read(fn):
            x = z.read(m[fn])
            assert sha(x) == index[fn]
            return x

        for j, s in enumerate(sorted(items, key=lambda s: m[items[s][0][1]].header_offset)):
            (hp, fp), ident, dev = items[s]
            h = read(hp)
            v = read(fp)

            # Some 1.0.0 Chinese headers are malformed. Never infer the missing
            # channel or its gain. Require a valid independently published header
            # on the byte-identical waveform, confirmed against both manifests.
            def unpack(h):
                tech = parse(h, s, kind)
                mv, reason = decode(v, tech, kind, j % 250 == 0)
                return tech, mv, reason

            try:
                tech, mv, reason = unpack(h)
            except (AssertionError, ValueError, IndexError, UnicodeError):
                if not cross:
                    raise
                tech = None
                summary["malformed_primary"] += 1
            if cross:
                ix, heads, sample = cross
                if s not in heads:
                    summary["unmatched_challenge_head"] += 1
                if (s in sample or tech is None) and s in heads:
                    other = get_hosted(CH, "challenge-2021", heads[s], ix[heads[s]])
                    t2, y2, r2 = unpack(other.read_bytes())
                    if tech is None:
                        tech, mv, reason = t2, y2, r2
                        summary["fallback_challenge"] += 1
                        if s in sample:
                            summary["sample_fallback"] += 1
                    else:
                        assert tech == t2 and reason == r2
                        summary["technical_crosscheck"] += 1
            if tech is None:
                bad["no_valid_header"] += 1
                continue
            units.update(zip(tech[1], tech[2]))
            summary["lead_reorder"] += int(tech[0] != LEADS)
            if mv is not None:
                pair = (sha(mv.tobytes()), sha(mv[:, ::2].tobytes()))
                if any(code in seen[i] for i, code in enumerate(pair)):
                    reason = "within"
                elif any(code in previous[i] for i, code in enumerate(pair)):
                    reason = "between"
                if reason == "ok":
                    for i, code in enumerate(pair):
                        seen[i].add(code)
                    hashes.append(" ".join(pair))
                    summary["over10"] += int(np.abs(mv).max() >= 10.0)
                    out.write(mv.tobytes())
                    ids.append(ident)
                    devices.append(id_map[dev])
                    rec.append(int(s[:5]) if name == "ptb" else int(s[2:]))
            if reason != "ok":
                bad[reason] += 1
            if cross and s not in cross[1]:
                summary["unmatched_" + reason] += 1
            if j % 2000 == 0:
                report("qc", name, j, len(ids), dict(bad))
        assert len(ids) + sum(bad.values()) == expected and len(ids) > 0
        out.seek(0)
        header(out, len(ids))
        assert out.tell() == prefix
    assert temp.stat().st_size == prefix + len(ids) * 12 * 5000 * 4
    assert len(np.load(temp, mmap_mode="r")) == len(ids)
    assert len(set(rec)) == len(rec)
    save_vector(name + "_id", np.asarray(ids, dtype=np.int64))
    save_vector(name + "_record", np.asarray(rec, dtype=np.int64))
    if name == "ptb":
        save_vector(name + "_device", np.asarray(devices, dtype=np.int64))
    (ROOT / (name + "_keys.txt")).write_text("\n".join(hashes) + "\n", "ascii")
    result = dict(
        n=expected,
        kept=len(ids),
        excluded=bad,
        unique=len(set(ids)),
        devices=len(set(devices)) if name == "ptb" else None,
        settings=[(g, z, n) for (g, z), n in units.items()],
        qc=summary,
        source=name,
    )
    (ROOT / (name + "_qc.json")).write_text(json.dumps(result, indent=2), encoding="utf8")
    temp.replace(target)
    report("ready", json.dumps(result))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", choices=["ptb", "shaoxing", "ningbo", "all"], default="all")
    p.add_argument("--wait", action="store_true")
    args = p.parse_args()
    for name in ["shaoxing", "ptb", "ningbo"] if args.source == "all" else [args.source]:
        f = ROOT / ("ptb.zip" if name == "ptb" else "china.zip")
        while args.wait and not f.is_file():
            if name == "shaoxing" and all(
                (ROOT / "china_parts" / f"{j * 4194304}.block").is_file()
                for j in [*range(138), 592, 593, 594, 595]
            ):
                break
            time.sleep(20)
        run(name)
''',
    'validation/gpu_curve.py': r'''"""Calibration-size sensitivity only. Exact frequency bins, vectorized fixed-mask interpolation.
CPU reference replays include the beginning of each run and all threshold neighbours.
"""

from engine import (
    audit,
    chunks,
    config,
    dump,
    locked,
    memmap,
    mode_masks,
    np,
    path,
    persist,
    sp,
    track,
    write,
)


def plan(t, cfg):
    freq = sp.FREQ[:1250]
    meta = {}
    for c, intervals in enumerate(mode_masks(cfg)):
        for lo, hi in set(intervals):
            l = max(0, np.searchsorted(freq, lo))
            r = min(1249, np.searchsorted(freq, hi, side="right") - 1)
            if l >= r:
                continue
            for b in range(l, r + 1):
                for i in [b, -b] if l > 0 else [b]:
                    meta[c * 2500 + i % 2500] = (
                        c * 2500 + l,
                        c * 2500 + r,
                        (freq[b] - freq[l]) / (freq[r] - freq[l]),
                    )
    if not meta:
        return None
    j = list(meta.keys())
    a, b, w = zip(*meta.values())
    return [
        t.tensor(q, device="cuda", dtype=t.float32 if i == 3 else t.int64)
        for i, q in enumerate((j, a, b, w))
    ]


def gpu_clean(t, raw, spec, cfg):
    # A real scalar applied to every FFT coefficient followed by the inverse is linear scaling.
    x = raw * float(cfg["scale"])
    if spec is None:
        return x
    a = t.fft.fft(x, dim=-1)
    b = a.flatten(1)
    j, l, r, w = spec
    v = t.abs(b.index_select(1, l))
    u = t.abs(b.index_select(1, r))
    b.index_copy_(1, j, t.polar(v + (u - v) * w, t.angle(b.index_select(1, j))))
    return t.fft.ifft(a, dim=-1).real.contiguous()


def run_curve(net, name):
    tag = "curve_" + name
    if path(tag).exists():
        return
    cfg = config("curvecfg_" + name)
    specs = [c for n in cfg.values() for c in n["draws"]]
    evalix = memmap("curve_test")
    assert len(evalix) == 22441 and len(specs) == 16
    x = memmap("mimic")
    t = net.t
    with t.inference_mode():
        params = [plan(t, c) for c in specs]
        a, start, step, tmp, p = persist("accelerated_" + tag, len(evalix), len(specs))
        # Use a fixed work buffer; each input remains isolated from other signals.
        for s in range(start, len(a), 32):
            j = evalix[s : s + 32]
            v = sp._mv(x, j)
            raw = t.from_numpy(v).to("cuda")
            q = []
            for spec, configval in zip(params, specs):
                clean = gpu_clean(t, raw, spec, configval)
                if len(v) == 32 and net.use:
                    if 32 not in net.graphs:
                        net.graph(32)
                    g, buf, o = net.graphs[32]
                    buf.copy_(clean)
                    g.replay()
                    q.append(o.clone())
                else:
                    q.append(net.direct(clean))
            a[s : s + len(j)] = t.stack(q, 1).cpu().numpy()
            track(a, step, s + len(j), tag)
        assert np.isfinite(a).all()
        err = []
        changes = 0
        near = 0
        for i, c in enumerate(specs):
            close = np.where(abs(a[:, i] - 0.197) <= 2e-5)[0]
            near += len(close)
            use = np.unique(np.r_[np.arange(64), close])
            for block in chunks(use, 32):
                w = sp._mv(x, evalix[block])
                pred = net.run(locked(w, c), False)
                err.extend(abs(pred - a[block, i]))
                changes += int(
                    ((pred.astype(float) >= 0.197) != (a[block, i].astype(float) >= 0.197)).sum()
                )
                a[block, i] = pred
        mx = float(max(err))
        write("validation_" + name, dict(mx=mx, n=len(err), near=near, changes=changes))
        audit(("validated curve", name, len(err), near, changes, mx))
        if mx >= 2.0e-5:
            from execute import curve

            curve(net, name)
        else:
            dump(tag, a)
        del a
        tmp.unlink()
''',
    'validation/head_metrics.py': r'''"""Additional supervised heads and the independent Mini comparator."""

from heads_eval import CUTS, FOLDER, M, design, hashlib, load, np, ref_flag, screen
import performance, json
import stats_inference as st
from scipy.stats import norm


def rv(x):
    return f"{x:.6f}" if x >= 1e-5 or x == 0 else f"{x:.2g}"


def fmt(x, m):
    def val(t):
        return (f"{t:+.2g}" if 0 < abs(t) < 0.5 * 10 ** (-m) else f"{t:+.{m}f}").replace("-", "−")

    return val(x[0]) + " [" + ", ".join(val(v) for v in x[1:]) + "]"


def wilson(k, n):
    p = k / n
    z = norm.ppf(0.975)
    a = 1 + z * z / n
    b = (p + z * z / 2 / n) / a
    r = z * np.sqrt(p * (1 - p) / n + z * z / 4 / n**2) / a
    return f"{p * 100:.2f}% [{100 * max(0, b - r):.2f}, {100 * (b + r):.2f}]"


def screen_inputs():
    keys, _ = design()
    b = screen()
    y = np.array([1 if b[k]["e"].hi < 50 else 0 if b[k]["e"].lo >= 50 else -1 for k in keys])
    assert tuple(np.bincount(y + 1)) == (567, 16482, 5403)
    k, _, z, _ = performance.read()
    position = {v: i for i, v in enumerate(k)}
    sel = np.array([position[v] for v in keys])
    assert (np.sort(sel) == np.flatnonzero([not ref_flag(v) for v in k])).all()
    ablate = performance.results("ablate", k)
    performance.withfix(z, ablate)
    ef40 = np.array([z[f][sel] for f in ["sl", "single", "locked_batch", "locked_single"]])
    with np.load(FOLDER / "head_scores.npz", allow_pickle=False) as src:
        scores = src["scores"].astype(float)
        diag = src["diag"]
    assert scores.shape == (4, 22452, 79)
    assert np.isfinite(scores).all() and scores.min() >= 0 and scores.max() <= 1
    return ef40, scores, y, diag


def flags40_50(ef40, scores):
    tags = ["EF ≤40%", "EF <50%", "Five-year atrial fibrillation"]
    cuts = [0.197, *CUTS[:2]]
    al = [ef40, scores[:, :, 0], scores[:, :, 1]]
    tables = []
    flip = []
    for tag, c, q in zip(tags, cuts, al):
        label = q >= c
        flip.append(label[0] != label[1])
        for i, j, t in [
            (0, 1, "Batch to singleton"),
            (2, 3, "Fixed batch to fixed singleton"),
            (0, 3, "Batch to fixed singleton"),
        ]:
            up = sum(~label[i] & label[j])
            down = sum(label[i] & ~label[j])
            delta = np.abs(q[i] - q[j])
            tables.append(
                [
                    tag + " · " + t,
                    f"{down + up:,}",
                    wilson(up + down, M),
                    f"{down:,} / {up:,}",
                    rv(delta.mean()),
                    rv(np.quantile(delta, 0.95)),
                    rv(delta.max()),
                ]
            )
    u = np.sum(flip, axis=0)
    assert flip[0].sum() == 1628

    return dict(
        switches=tables,
        any=int(sum(u >= 1)),
        multiple=int(sum(u >= 2)),
        both_ef=int(sum(flip[0] & flip[1])),
    )


def calc50(q, y):
    good = y >= 0
    p = q[[0, 1, 3]][:, good]
    yy = y[good]
    path = FOLDER / "ef50_stats.npz"
    digest = hashlib.sha256(p.tobytes() + yy.tobytes()).hexdigest()
    original = (st.C, performance.C)
    st.C = performance.C = 0.268
    try:
        if not path.exists():
            ans = st.paired(p, yy, reps=5000, dca_on=False)
            np.savez(path, point=ans["point"], ci=ans["ci"], digest=digest)
        with np.load(path, allow_pickle=False) as f:
            assert f["digest"].item() == digest
            e = f["point"]
            ci = f["ci"]
        extra = performance.measure({"fixed": q[2][good]}, yy, ["fixed"], 0)
        pe, ne = yy == 1, yy == 0
        rows = []
        erows = []
        diffs = []
        details = []
        verdict = []
        for j, name in enumerate(["Original batch", "Singleton", "Fixed singleton", "Fixed batch"]):
            pr = (
                e[j]
                if j != 3
                else np.r_[extra["p"][0, :3], extra["p"][0, 3:5] / 100, np.nan, extra["cal"][0]]
            )
            a = q[[0, 1, 3, 2][j], good] >= 0.268
            b = p[0] >= 0.268
            ok = a == pe
            ok0 = b == pe
            assert abs(np.mean(a[pe]) - pr[3]) < 1e-8 and abs(np.mean(~a[ne]) - pr[4]) < 1e-8
            rows.append(
                [
                    name,
                    *[f"{v:.4f}" for v in pr[:3]],
                    *[f"{v:.3f}" for v in pr[6:9]],
                    *[f"{100 * v:.2f}%" for v in pr[3:5]],
                ]
            )
            erows.append(
                [
                    name,
                    f"{(a & pe).sum():,}",
                    f"{(~a & pe).sum():,}",
                    f"{(a & ne).sum():,}",
                    f"{(~a & ne).sum():,}",
                    f"{(~ok & ok0).sum():,}",
                    f"{(ok & ~ok0).sum():,}",
                    f"{int(ok0.sum()) - int(ok.sum()):+,}",
                ]
            )
            if j in [1, 2]:
                auc, z = st.delong(yy, p[0], p[j])
                assert abs(auc[0] - ci[j, 0, 0]) < 1.0e-8
                passed = [auc[1] > -0.005, ci[j, 1, 1] > -0.005, ci[j, 2, 2] < 0.002]
                diffs.append([name, fmt(auc, 5), fmt(ci[j, 1], 5), fmt(ci[j, 2], 5)])
                for k, tag in enumerate(["sens", "spec", "error"], 3):
                    x, y1, n, span, _, pv = st.binary(yy, p[0], p[j], tag)
                    assert abs(span[0] - ci[j, k, 0]) < 1e-8
                    passed.append(span[2] < 0.005 if tag == "error" else span[1] > -0.005)
                    details.append(
                        [
                            name + " · " + ["Sensitivity", "Specificity", "Error rate"][k - 3],
                            f"{n:,}",
                            fmt(span * 100, 3),
                            fmt(ci[j, k] * 100, 3),
                            f"{pv:.3g}",
                        ]
                    )
                passed.extend([ci[j, 9, 2] < 0.05, ci[j, 10, 2] < 0.05])
                verdict.append((passed, auc[1] > -0.002, span[2] < 0.001))
        assert e.shape == (3, 12)

    finally:
        st.C, performance.C = original
    return dict(metrics=rows, errors=erows, differences=diffs, binary=details, criteria=verdict)


def mini():
    # Copy only the two frozen scalar operating points for the technical negative control.
    from heads_mini import CUTS_MINI

    cut, alt = CUTS_MINI
    k, _, z, _ = performance.read()
    u, v, ok, old = np.asarray(performance.results("mini_fast", k)).T
    ok = ok.astype(bool)
    hold = np.array([not ref_flag(i) for i in k])
    full = np.ones(len(k), bool)
    assert ok.sum() == 23961 and np.all(ok == np.isfinite(old)) and np.isfinite(u + v).all()
    assert not np.any((old[ok] >= cut) != (u[ok] >= cut))
    edge = load("mini_near")
    assert np.array_equal(edge[:, :2], edge[:, 2:4])
    ctr = load("control_main")
    fd = load("mini_fast_main")
    diff = np.max([abs(np.subtract(ctr[j][:2], fd[j][:2])) for j in ctr])
    rows = []

    def add(tag, a, b, t, sel):
        a, b = a[sel], b[sel]
        down = ((a >= t) & (b < t)).sum()
        up = ((a < t) & (b >= t)).sum()
        delta = abs(a - b)
        rows.append(
            [
                tag,
                f"{len(a):,}",
                f"{t:.9f}",
                f"{down:,} / {up:,}",
                f"{100 * (down + up) / len(a):.4f}%",
                rv(delta.mean()),
                rv(delta.max()),
            ]
        )

    for tag, sel in [
        ("All screening", full),
        ("Eligible for both", ok),
        ("Numerical comparisons only", ~ok),
        ("Held out", hold),
    ]:
        add("SL ≤40% · " + tag, z["sl"], z["single"], 0.197, sel)
        add("Mini · " + tag, u, v, cut, sel)
    add("Mini · All screening matched positive rate", u, v, alt, full)
    assert not np.any((u >= cut) != (v >= cut))
    assert ((u >= alt) != (v >= alt)).sum() == 1 and ((u == alt) & (v < alt)).sum() == 1

    return dict(contrasts=rows, default_arithmetic_check=float(diff), near_threshold=len(edge))


if __name__ == "__main__":
    ef40, scores, y, checks = screen_inputs()
    ans = dict(
        screening=flags40_50(ef40, scores),
        ef50=calc50(scores[:, :, 0], y),
        mini=mini(),
        runtime=checks,
    )
    (FOLDER / "task_metrics.json").write_text(
        json.dumps(ans, default=lambda a: a.tolist(), indent=2), "utf8"
    )
''',
    'validation/heads_eval.py': r'''"""Frozen, first-screen holdout only. Every waveform and score stays local."""

from speed import (
    audit,
    d,
    export,
    get,
    hashlib as hashlib,
    json,
    load,
    mode_masks,
    np,
    ref_flag,
    score,
    screen,
    screened,
    session,
    sp,
)
from heads_fetch import model_file
from models.prepare import checked_bytes
from scipy.special import expit
from factorial import bybands
import gc

M = 22452
NAMES = ("ef50", "iaf", "multi")
MODES = ("batch", "single", "fixed_batch", "fixed_single")
SIZES = (1, 1, 77)
CUTS = (0.268, 0.207, None)
FOLDER = d / "head_runs"


def design():
    cut = json.loads(checked_bytes("src/hw_digital_biomarker_final.json"))
    for tag, c in zip(("LVEF < 50", "iAF5"), CUTS):
        assert cut[tag]["SL_sens_spec_threshold"] == c
    b = screen()
    keys = []
    for nm in ("main", "additional"):
        kk, _, _, _, ix = screened(nm, b)
        keys.extend(kk[i] for i in ix if not ref_flag(kk[i]))
    assert len(keys) == len(set(k[0] for k in keys)) == M
    sample = np.random.default_rng(202612304).choice(M, 256, replace=False)
    return keys, set(sample)


def load_models():
    import torch

    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    models = []
    for name in NAMES:
        model = torch.jit.load(str(model_file(name)), map_location="cpu").eval()
        path = model_file(name).with_name(name + ".onnx")
        export(model, path)
        models.append((model, session(path, 3)))
    return models


def compare(model, net, x, single, cut, size, test):
    import torch

    def gety(a):
        if size == 1:
            return score(net, a)[:, None]
        logits = net.run(
            None, {"x": np.ascontiguousarray(a, dtype=np.float32) * np.float32(1 / 0.0048)}
        )[0]
        return expit(logits)

    y = np.concatenate([gety(w[None]) for w in x]) if single else gety(x)
    assert y.shape == (len(x), size) and np.isfinite(y).all()
    near = np.zeros(len(x), bool) if cut is None else abs(y[:, 0] - cut) < 1e-5
    index = test | near
    diag = np.array([test.sum(), near.sum(), index.sum(), 0, 0], float)
    if index.any():

        def original(a):
            signal = torch.from_numpy(np.ascontiguousarray(a, dtype=np.float32)) * (1 / 0.0048)
            return torch.sigmoid(model(signal)).numpy()

        with torch.inference_mode():
            z = (
                np.concatenate([original(w[None]) for w in x[index]])
                if single
                else original(x)[index]
            )
        error = abs(y[index] - z)
        diag[3] = error.max()
        if cut is not None:
            diag[4] = np.sum((y[index] >= cut) != (z >= cut))
            y[near] = z[near[index]]
        if error.max() > 1.0e-4:
            raise ArithmeticError("Conversion mismatch")
    return y, diag


def grouped():
    b = screen()
    cfg = load("ref")
    alpha = np.float32(cfg["scale"])
    beta = mode_masks(cfg)
    for nm in ("main", "additional"):
        kk, _, _, x, ix = screened(nm, b)
        eligible = set(i for i in ix if not ref_flag(kk[i]))
        ba = get(nm + "_sl.pkl")[1]
        sa = get(nm + "_single.pkl")[1]
        subj = [v[0] for v in kk]
        order = np.concatenate(list(sp.groups(len(kk), 1, subj)))
        assert np.array_equal(order, np.arange(len(kk)))
        for idx, bc in zip(sp.groups(len(kk), 10000, subj), ba, strict=True):
            assert bc["n"] == len(idx)
            a = np.float32(bc["scale"])
            B = mode_masks(bc)
            use = [i for i in idx if i in eligible]
            for st in range(0, len(use), 32):
                j = use[st : st + 32]
                yield [kk[i] for i in j], j, x, a, B, sa, alpha, beta


def waves(j, x, a, B, sa, alpha, beta):
    wave = sp._mv(x, j)
    r = [sa[i] for i in j]
    c = np.array([t["scale"] for t in r], np.float32)
    yield sp._flatten(sp._scaled(wave, a), B)
    yield bybands(sp._scaled(wave, c[:, None, None]), r)
    fix = sp._flatten(sp._scaled(wave, alpha), beta)
    yield fix
    solo = np.concatenate([sp._flatten(sp._scaled(w[None], alpha), beta) for w in wave])
    assert np.array_equal(fix, solo)
    yield solo


def run():
    FOLDER.mkdir(parents=True, exist_ok=True)
    keys, sample = design()
    modelz = load_models()
    off = 0
    for kk, *args in grouped():
        end = off + len(kk)
        assert kk == keys[off:end]
        test = np.array([i in sample for i in range(off, end)])
        path = FOLDER / f"part_{off}.npz"
        if not path.exists():
            diag = []
            scores = []
            for t, arr in enumerate(waves(*args)):
                steps = []
                for pair, c, n in zip(modelz, CUTS, SIZES):
                    v, u = compare(*pair, arr, t % 2 == 1, c, n, test)
                    steps.append(v)
                    diag.append(u)
                scores.append(np.column_stack(steps))
            tmp = path.with_suffix(".tmp")
            with tmp.open("wb") as f:
                np.savez(f, scores=np.stack(scores), diag=diag)
            tmp.replace(path)
            if end % 512 < 32 or end <= 100 or end == M:
                audit(("heads complete", end, M))
        off = end
    assert off == M
    gc.collect()
    combine()


def combine():
    keys, _ = design()
    off = 0
    v = []
    di = []
    for kk, *_ in grouped():
        assert kk == keys[off : off + len(kk)]
        with np.load(FOLDER / f"part_{off}.npz") as f:
            v.append(f["scores"])
            di.append(f["diag"])
        off += len(kk)
    y = np.concatenate(v, axis=1)
    diag = np.array(di).reshape(-1, 4, 3, 5)
    assert y.shape == (4, M, sum(SIZES))
    checks = diag.sum(0)
    checks[:, :, 3] = diag[:, :, :, 3].max(0)
    assert np.all(checks[:, :, 0] == 256)
    np.savez(FOLDER / "head_scores.npz", scores=y, diag=checks)
    audit(("head checks n,near,unique,max error,discordant", np.round(checks.max(0), 8)))


if __name__ == "__main__":
    run()
''',
    'validation/heads_fetch.py': r'''"""Public HeartWise signal weight pins, released under Apache 2.0. No clinical inputs."""

from pathlib import Path
import os, time, requests, hashlib

root = Path(os.environ["MIMIC_ROOT"]) / "validation_results" / "head_weights"
pins = {
    "ef50": (
        "EfficientNetV2_LVEF_under_50",
        "f3d8d94e703c0172be43f1267611d14a36b464eb",
        "lvef_under_50.pt",
        7163657,
        "01cf98fe6afc3bf70cf1c57f30ceaa673c6154506c22f2019976722b129d7d95",
    ),
    "iaf": (
        "EfficientNetV2_AFIB_5y",
        "0c410e854b60335c09c7e8ba13eb583311dd9600",
        "afib_5y.pt",
        7149437,
        "f5dabb07ba82f982cdf18a068838400788eeafa30c48b0d4d0ab83c5bac862b1",
    ),
    "multi": (
        "EfficientNetV2_77_Classes",
        "82274f2e6da2414ab37f209fd9bbb8d480f9543a",
        "efficientnet_deepecg_unscaled.pt",
        7192157,
        "247fa9b57dfc1f8ea2c968302a8e88cf6bbe0ba48f61a75468b8fa47d19568a4",
    ),
    "mse": (
        "deepecg-sl_finetuned_LVEF_MHI",
        "1ee6698a37599e4e9ea0ba4c1a5baa010f0da436",
        "LVEF_MSE_SL.pt",
        6112102,
        "cc46c6e95f7e9e138f1460747ce3545db9e932a2431963bd478561b65f4926b7",
    ),
}


def model_file(name, download=False):
    repo, commit, fn, n, sha = pins[name]
    path = root / fn
    url = f"https://huggingface.co/heartwise/{repo}/resolve/{commit}/{fn}"

    def valid(b):
        return len(b) == n and hashlib.sha256(b).hexdigest() == sha

    if download and not path.exists():
        root.mkdir(parents=True, exist_ok=True)
        for i in range(6):
            try:
                r = requests.get(url, timeout=(12, 65))
                if r.ok and valid(r.content):
                    with path.open("xb") as f:
                        f.write(r.content)
                    break
            except requests.RequestException:
                pass
            time.sleep(2**i)
    if not path.is_file() or not valid(path.read_bytes()):
        raise RuntimeError("Missing or mismatched weight: " + name)
    return path


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(3) as pool:
        for result in pool.map(lambda s: model_file(s, True), pins):
            print("Verified", result.name, flush=True)
''',
    'validation/heads_mini.py': r'''"""Recheck the two fixed technical thresholds. No outcome comparisons.

For a fresh local replay, first populate the paired Mini caches with
  python ../screening/screening_io.py
  python ../screening/screening_io.py --default
then run this file in its own process with default CPU subnormal handling.
"""

from speed import FrozenPair, screen, screened, load, exists, put, sp, np

CUTS_MINI = (0.7339840531349182, 0.6641023755073547)


def replay():
    b = screen()
    model = FrozenPair("cpu", threads=2)
    t = model.torch

    def predict(w, feat):
        return t.sigmoid(model.en((model._tensor(w), model._tensor(feat)))[:, 0]).cpu().numpy()

    rows = []
    for nm in ("main", "additional"):
        kk, tab, elig, x, ix = screened(nm, b, "adc")
        fast = load("mini_fast_" + nm)
        f, _ = sp.mini_metadata(tab, model.transformer, elig)
        with t.inference_mode():
            for start in range(0, len(ix), 32):
                j = ix[start : start + 32]
                a = np.asarray([fast[kk[i]][:2] for i in j])
                sel = np.flatnonzero((abs(a[:, :, None] - CUTS_MINI) < 1.0e-5).any((1, 2)))
                if not len(sel):
                    continue
                p = predict(sp.mini_ecg(x, j, model.en_limit), f[j])
                for loc in sel:
                    i = j[loc]
                    solo = predict(sp.mini_ecg(x, [i], model.en_limit), f[[i]])[0]
                    rows.append([*a[loc], p[loc], solo, fast[kk[i]][2], fast[kk[i]][3]])
    data = np.array(rows).reshape(-1, 6)
    if exists("mini_near"):
        np.testing.assert_equal(data, load("mini_near"))
    else:
        put("mini_near", data)
    print(
        "Default CPU threshold-near pairs",
        len(data),
        "identical",
        np.array_equal(data[:, :2], data[:, 2:4]),
    )


if __name__ == "__main__":
    replay()
''',
    'validation/margins.py': r'''"""Paired estimates and performance margins. All tests use unrounded limits."""

from stats_inference import ROOT, binary, delong, hashlib, inputs, norm, np, sys
import json

NAMES = [
    "AUROC",
    "Average precision",
    "Brier score",
    "Sensitivity",
    "Specificity",
    "Error rate",
    "Intercept",
    "Slope",
    "Calibration in the large",
    "Absolute intercept",
    "Absolute slope error",
    "Absolute calibration offset",
]
MD = {0: 0.005, 1: 0.005, 2: 0.002, 3: 0.005, 4: 0.005, 5: 0.005, 9: 0.05, 10: 0.05}


def val(a, k=3, s=False):
    if abs(a) < 0.5 * 10 ** (-k):
        a = 0.0
    return (f"{a:+.{k}f}" if s and a != 0 else f"{a:.{k}f}").replace("-", "−")


def ci(t, k=3, scale=1, s=True):
    a, b, c = t * scale
    return f"{val(a, k, s)} [{val(b, k, s)}, {val(c, k, s)}]"


def fmtp(p):
    return "<0.0001" if p < 0.0001 else ">0.9999" if p > 0.9999 else f"{p:.4f}"


def yn(v):
    return "Pass" if v else "Not met"


def sign(i):
    return 1 if i in (0, 1, 3, 4) else -1


def pc(i):
    return 100 if i in (3, 4, 5) else 1


def dec(i):
    return 3 if pc(i) == 100 else 6 if i < 3 else 4


def test(t, y, p, j, i, strict=False):
    margin = MD[i] if not strict else {0: 0.002, 5: 0.001}[i]
    direction = sign(i)
    pair = None
    score = None
    boot = t["ci"][j, i]
    if i == 0:
        est, score = delong(y, p[0], p[j])
    elif i in [3, 4, 5]:
        pair = binary(y, p[0], p[j], {3: "sens", 4: "spec", 5: "error"}[i])
        est, score = pair[3:5]
    else:
        est = boot
    assert abs(est[0] - boot[0]) < 1.0e-9
    ni = (est[1] > -margin) if direction == 1 else (est[2] < margin)
    eq = est[1] > -margin and est[2] < margin
    pni = peq = "—"
    if score is not None:
        pni = norm.sf(direction * score(-margin * direction))
        peq = max(pni, norm.sf(-direction * score(margin * direction)))
        assert bool(pni < 0.025) == bool(ni) and bool(peq < 0.025) == bool(eq)
        pni = fmtp(pni)
        peq = fmtp(peq)
    d = dec(i)
    c = pc(i)
    values = [
        NAMES[i] + (" (strict)" if strict else ""),
        val(-direction * margin * c, 3 if c == 1 else 1, True),
        ci(est, d, c),
        pni,
        yn(ni),
        yn(eq),
    ]
    return ni, eq, values, pair, peq


def ni_tables(t, y, p, j):
    decisions = []
    checks = []
    pairs = []
    flag = True
    tight = True
    equiv = True
    for i in MD:
        for strict in [False, True] if i in (0, 5) else [False]:
            ni, eq, values, pair, peq = test(t, y, p, j, i, strict)
            if not strict:
                flag = flag and ni
                if i in (3, 4, 5):
                    equiv = equiv and eq
            tight = tight and ni
            decisions.append(values)
            if strict:
                continue
            if pair:
                u, v, n, _, _, m = pair
                gain, loss = (u, v) if i != 5 else (v, u)
                pairs.append([NAMES[i], f"{n:,}", f"{int(loss):,}", f"{int(gain):,}", fmtp(m), peq])
    for i in (0, 3, 4, 5, 6, 7, 8):
        checks.append([NAMES[i], ci(t["ci"][j, i], dec(i), pc(i))])
    return flag, tight, equiv, decisions, pairs, checks


def results_by_method(data, y, scores, names):
    out = {}
    for j, name in enumerate(names[1:], 1):
        main, strict, equal, limits, discordant, intervals = ni_tables(data, y, scores, j)
        out[name] = dict(
            usual=main,
            strict=strict,
            binary_equivalence=equal,
            tests=limits,
            pairs=discordant,
            paired_intervals=intervals,
        )
    return out


def export_all():
    out = {}
    for transfer, label in [(False, "primary"), (True, "transfer")]:
        with np.load(ROOT / ("stats_" + label + ".npz"), allow_pickle=False) as src:
            data = dict(src)
        *_, names, valid, y, p = inputs(transfer)
        assert data["digest"].item() == hashlib.sha256(y.tobytes() + p.tobytes()).hexdigest()
        out[label] = results_by_method(data, y, p, list(names))
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "diagnoses"))
    from additional_tests import inputs as controls

    y, p, digest = controls()
    with np.load(
        ROOT.parent / "diagnosis_results" / "alternative_results.npz", allow_pickle=False
    ) as src:
        data = dict(src)
    assert data["digest"].item() == digest
    out["static_controls"] = results_by_method(
        data, y, p, ["batch", "millivolts", "notch", "scale", "scale and notch", "bands"]
    )
    (ROOT / "paired_limits.json").write_text(
        json.dumps(out, indent=2, default=lambda x: x.tolist()), "utf8"
    )


if __name__ == "__main__":
    export_all()
''',
    'validation/public_signals.py': r'''"""Stream all eligible public inputs in fixed, subject-preserving order."""

from reference_sets import (
    audit,
    chunks,
    config,
    d,
    dump,
    here,
    memmap,
    mode_masks as mode_masks,
    names,
    np,
    os,
    path as path,
    prepare,
    read as read,
    results as results,
    sp,
    sys,
    time as time,
    write,
)
import concurrent.futures as cf

scratch = here / "public_tmp"


def fname(name, kind):
    return scratch / (name + "_" + kind + ".npy")


def pub(name, kind="raw"):
    return np.load(fname(name, kind), mmap_mode="r", allow_pickle=False)


def arrange(name):
    assert name in names[1:]
    scratch.mkdir(exist_ok=True)
    if fname(name, "raw").exists():
        return
    ids = memmap(name + "_id")
    x = memmap(name)
    groups = list(sp.groups(len(ids), 10000, ids))
    order = np.concatenate(groups)
    sm = list(sp.groups(len(ids), 256, ids))
    assert np.array_equal(order, np.concatenate(sm))
    dump(name + "_order", order)
    tmp = fname(name, "raw").with_suffix(".tmp")
    sortedx = np.lib.format.open_memmap(tmp, "w+", shape=(len(ids), 12, 2500), dtype="float32")
    loc = np.argsort(order)
    for j in chunks(np.arange(len(ids)), 64):
        sortedx[loc[j]] = sp._mv(x, j)
    sortedx.flush()
    del sortedx
    tmp.replace(fname(name, "raw"))
    audit(("arranged", name, len(ids)))


def summary(x, lo, hi):
    m = np.empty((hi - lo, 2500), np.float32)
    for j in range(lo, hi, 64):
        block = x[j : min(hi, j + 64), 0]
        m[j - lo : j - lo + len(block)] = np.abs(np.fft.fft(block, axis=-1))
    scalar = sp.TARGET / m.mean(0).mean()
    del m
    sums = np.zeros((12, 2500), np.float32)
    for j in range(lo, hi, 32):
        z = np.abs(np.fft.fft(sp._scaled(x[j : min(hi, j + 32)], scalar), axis=-1))
        z[0] += sums
        sums = np.add.accumulate(z, axis=0, out=z)[-1]
    m = sums / (hi - lo)
    pk = sp._peaks(m[0])
    bands = [sp._bands(a, pk) if pk else [] for a in m]
    return sp._summary(scalar, pk, bands, hi - lo)


def bulkcfg(name):
    ids = memmap(name + "_id")
    x = pub(name)
    for limit in [10000, 256]:
        tag = "batch_" + name + str(limit)
        if (d / (tag + ".json")).exists():
            continue
        cfg = []
        s = 0
        for g in sp.groups(len(ids), limit, ids):
            cfg.append(summary(x, s, s + len(g)))
            s += len(g)
        assert s == len(x)
        write(tag, cfg)
        audit(("spectra", name, limit, len(cfg)))


def single(args):
    name, s, end = args
    x = pub(name)
    dest = np.load(fname(name, "single").with_suffix(".tmp"), mmap_mode="r+")
    for i in range(s, end):
        y, info = sp._single(x[i : i + 1], fast=True)
        if i % 2048 == 0:
            y0, _ = sp._single(x[i : i + 1], fast=False)
            assert np.max(abs(y - y0)) < 2e-6
        dest[i] = y[0]
    del dest
    return s


def singleton(name, workers=3):
    if fname(name, "single").exists():
        return
    n = len(pub(name))
    tmp = fname(name, "single").with_suffix(".tmp")
    tag = name + "_resume"
    if not tmp.exists():
        v = np.lib.format.open_memmap(tmp, "w+", shape=(n, 12, 2500), dtype="float32")
        del v
        write(tag, [])
    done = config(tag)
    tasks = [(name, i, min(n, i + 64)) for i in range(0, n, 64) if i not in done]
    with cf.ProcessPoolExecutor(workers) as pool:
        futures = [pool.submit(single, u) for u in tasks]
        for f in cf.as_completed(futures):
            done.append(f.result())
            if len(done) % 16 == 0:
                write(tag, done)
                audit(("single prep", name, len(done) * 64, n))
    assert sorted(done) == list(range(0, n, 64))
    write(tag, done)
    tmp.replace(fname(name, "single"))
    audit(("single done", name, n))


def prepare_public(name):
    arrange(name)
    prepare(name)
    bulkcfg(name)
    singleton(name, int(os.getenv("ECG_WORKERS", "3")))


if __name__ == "__main__":
    for n in sys.argv[1:]:
        prepare_public(n)
''',
    'validation/reference_sets.py': r'''"""Reference separation, fixed ordering, and predeclared reference-size experiments."""

import os, sys, hashlib, json, time
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent / "screening"), str(here.parent / "cohort")]
from factorial import (
    FrozenPair as FrozenPair,
    audit,
    base,
    chunks,
    ecg as ecg,
    get as get,
    inputs as inputs,
    key as key,
    load,
    mode_masks as mode_masks,
    np,
    ref_flag,
    save as save,
    screened,
    sp,
    store as store,
    summarise,
)
from performance import read, estimate, results

d = base / "validation_results"
d.mkdir(parents=True, exist_ok=True)
names = ["mimic", "ptb", "shaoxing", "ningbo"]


def path(name):
    return d / (name + ".npy")


def dump(name, z):
    p = path(name)
    tmp = p.with_suffix(".tmp")
    with tmp.open("wb") as f:
        np.save(f, z, allow_pickle=False)
    tmp.replace(p)


def memmap(name):
    return np.load(path(name), mmap_mode="r")


def write(name, obj):
    out = d / (name + ".json")
    tmp = out.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(obj, ensure_ascii=False, allow_nan=False, default=lambda a: a.tolist()), "utf8"
    )
    tmp.replace(out)


def config(name):
    return json.loads((d / (name + ".json")).read_text("utf8"))


# Retain the exact site-specific sampling key.
def ordered(ids, nm):
    return sorted(
        range(len(ids)),
        key=lambda i: hashlib.sha256(f"P4-reference|{nm}|{ids[i]}".encode()).digest(),
    )


def mimic():
    if path("mimic").exists():
        return
    keys, rows, z, y = read()
    del rows
    index = {k: i for i, k in enumerate(keys)}
    assert len(index) == 24941
    # Materialize only first-screen inputs in the common, unchanged patient order.
    tmp = d / "mimic.tmp"
    x = np.lib.format.open_memmap(tmp, "w+", shape=(len(keys), 12, 5000), dtype="float32")
    seen = np.zeros(len(keys), int)
    for nm in ["main", "additional"]:
        kk, _, _, w, ix = screened(nm, index)
        for j in chunks(ix, 128):
            a = [index[kk[i]] for i in j]
            x[a] = w[j]
            seen[a] += 1
    assert (seen == 1).all()
    x.flush()
    del x
    dump("mimic_id", np.array([int(k[0]) for k in keys], dtype=np.int64))
    dump("y", y)
    R = np.array([ref_flag(k) for k in keys])
    assert R.sum() == 2489
    dump("mimic_orig", np.column_stack((z["sl"], z["small"], z["single"])))
    res = results("ablate", keys)
    dump("mimic_local", np.array([[r["locked_batch"], r["locked_single"]] for r in res]))
    write("ref_mimic", load("ref"))
    dump("mimic_hold", np.flatnonzero(~R))
    fill = [i for i in ordered(memmap("mimic_id"), "mimic") if not R[i]][:11]
    R[fill] = True
    dump("mimic_sample", np.flatnonzero(R))
    dump("curve_test", np.flatnonzero(~R))
    tmp.replace(path("mimic"))
    audit(("MIMIC", len(keys), int(R.sum())))


def prepare(name):
    if name == "mimic":
        mimic()
    x = memmap(name)
    ids = memmap(name + "_id")
    assert x.shape == (len(ids), 12, 5000) and x.dtype == np.float32
    if name != "mimic":
        uid, j = np.unique(ids, return_index=True)
        pool = j[ordered(uid, name)[:2500]]
        held = np.flatnonzero(~np.isin(ids, ids[pool]))
        assert not set(ids[held]) & set(ids[pool]) and len(pool) == 2500
        dump(name + "_hold", held)
        dump(name + "_sample", pool)
        cfg = summarise([(x, pool)])
        write("ref_" + name, cfg)
        audit(("holdout", name, len(ids), len(uid), len(held), len(np.unique(ids[held]))))
    if (d / ("curvecfg_" + name + ".json")).exists():
        return
    pool = memmap(name + "_sample")
    # Buffer only the local calibration pool, not the deployment stream.
    t = d / ("cal_" + name + ".tmp")
    sub = np.lib.format.open_memmap(t, "w+", shape=(2500, 12, 5000), dtype=np.float32)
    for j in chunks(np.arange(2500), 48):
        sub[j] = x[pool[j]]
    mag = np.concatenate(
        [
            np.abs(np.fft.fft(sp._mv(sub, j)[:, 0], axis=-1)).mean(-1, dtype=np.float64)
            for j in chunks(np.arange(2500), 32)
        ]
    )
    assert np.min(mag) > 0
    seed = 483101 + names.index(name)
    rng = np.random.default_rng(seed)
    picks = np.array([rng.permutation(2500) for _ in range(1000)])
    means = mag[picks].cumsum(axis=1)
    confs = {}
    original = sp.TARGET / mag.mean()
    for size in [50, 100, 250, 500, 1000, 2500]:
        scales = sp.TARGET / (means[:, size - 1] / size)
        draws = []
        if size == 2500:
            sets = [np.arange(2500)]
        else:
            sets = [
                picks[np.argmin(abs(scales - v)), :size]
                for v in np.quantile(scales, [0.05, 0.5, 0.95])
            ]
        for j in sets:
            a = summarise([(sub, j)])
            draws.append(a)
        confs[str(size)] = dict(
            n=size,
            pr=np.percentile(scales, [2.5, 50, 97.5]),
            dev=float(np.percentile(abs(scales / original - 1), 95)),
            draws=draws,
        )
        audit(("cfg", name, size, [len(a["peaks_hz"]) for a in draws]))
    write("curvecfg_" + name, confs)
    del sub
    t.unlink()


if __name__ == "__main__":
    prepare(sys.argv[1])
''',
    'validation/rhythm.py': r'''"""Isolate the AF keyword flag without changing any frozen variables."""

from reference_sets import dump, ecg, key, np, read
import re
import clinical_records as m


def run():
    k, rows, z, y = read()
    target = {key(r): r["q"][0] for r in rows}
    prior = m.af
    m.af = re.compile(r"\b(?:atrial fib(?:rillation)?|a[- ]?fib|afib)\b")
    try:
        out, _, _ = m.mm(ecg / "machine_measurements.csv", target, target)
    finally:
        m.af = prior
    v = np.array(
        [out.get(j, (0, None))[1] if r["af"] != None else None for j, r in zip(k, rows)], float
    )
    assert (
        len(v) == 24941
        and np.nansum(v) > 100
        and (np.isnan(v) | (v <= np.array([r["af"] for r in rows], float))).all()
    )
    dump("af_only", v)
    print("AF keyword count", int(np.nansum(v)))


if __name__ == "__main__":
    run()
''',
    'validation/sampling.py': r'''"""Sensitivity to the size of the reference pool."""

from public_signals import (
    audit,
    chunks,
    config,
    d,
    memmap,
    names,
    np,
    pub,
    read,
    results,
    sp,
    sys,
    time,
    write,
)


def replicate(t):
    idx = memmap(t + "_sample")
    if t == "mimic":
        k, rows, z, y = read()
        vals = np.array([entry["feat"][-1] for entry in results("ablate", k)], float)[idx]
    else:
        x = pub(t)
        j = np.isin(memmap(t + "_order"), idx)
        vals = np.concatenate(
            [
                np.abs(np.fft.fft(x[a, 0, :], axis=-1)).mean(1, dtype=float)
                for a in chunks(np.flatnonzero(j), 32)
            ]
        )
    assert len(vals) == 2500 and np.min(vals) > 0
    mu = vals.mean()
    assert abs(sp.TARGET / mu - config("curvecfg_" + t)["2500"]["pr"][1]) < 2e-6
    rng = np.random.default_rng(209030 + names.index(t))
    sizes = np.array([50, 100, 250, 500, 1000, 2500])
    draw = []
    for _ in range(100):
        accum = np.cumsum(vals[rng.integers(0, 2500, (50, 2500))], axis=1)
        draw.append(np.abs(mu * sizes / accum[:, sizes - 1] - 1))
    dev = np.percentile(np.vstack(draw), 95, axis=0)
    write("stress_" + t, dict(dev=dev))
    audit((t, dev.round(5)))


if __name__ == "__main__":
    for name in names:
        while not (d / ("curvecfg_" + name + ".json")).exists():
            if "--wait" not in sys.argv:
                raise ValueError(name + " missing")
            time.sleep(25)
        replicate(name)
''',
    'validation/site_metrics.py': r'''"""Cross-site fixed preprocessing, deployment changes and reference-size summaries."""

from reference_sets import config, estimate, memmap, names, np, read, results, write
from performance import C, withfix
from scipy.stats import norm
from stats_profiles import profiles

labels = ["MIMIC-IV", "PTB-XL", "Shaoxing", "Ningbo"]
lb = dict(zip(names, labels))
sizes = [50, 100, 250, 500, 1000, 2500]


def pct(n, d):
    p = 100 * n / d
    return f"{n:,}/{d:,} ({p:.4f}%)" if 0 < p < 0.005 else f"{n:,}/{d:,} ({p:.2f}%)"


def ci(n, d):
    p = n / d
    z = norm.ppf(0.975)
    u = 1 + z * z / d
    a = (p + z * z / (2 * d)) / u
    b = z * np.sqrt(p * (1 - p) / d + z * z / (4 * d * d)) / u
    return f"{100 * max(0, a - b):.2f}–{100 * (a + b):.2f}%"


def num(x, m=3):
    return f"{x:.{m}f}"


def arm(a, b, c=C):
    pa = a >= c
    pb = b >= c
    d = abs(b - a)
    up = int((~pa & pb).sum())
    down = int((pa & ~pb).sum())
    n = len(d)
    total = up + down
    return [
        pct(total, n),
        ci(total, n),
        f"{down:,} / {up:,}",
        f"{100 * (b - a).mean():+.4f}",
        f"{100 * d.mean():.4f}",
        f"{100 * np.percentile(d, 95):.4f}",
        f"{100 * d.max():.5f}",
    ]


def cluster(x, u):
    # Sample clusters uniformly, then divide record counts in each replicate.
    g, j = np.unique(u, return_inverse=True)
    e = np.bincount(j, weights=x)
    n = np.bincount(j)
    rng = np.random.default_rng(20261230)
    rates = []
    for _ in range(100):
        b = rng.integers(0, len(g), size=(50, len(g)))
        rates.extend(e[b].sum(1) / n[b].sum(1))
    l, r = np.percentile(rates, [2.5, 97.5]) * 100
    return f"{l:.2f}–{r:.2f}%"


def cmpflag(a, b):
    return (np.asarray(a, float) >= C) != (np.asarray(b, float) >= C)


def diff(a, b):
    return int(cmpflag(a, b).sum())


def summary():
    rows = []
    choices = []
    tracks = []
    qa = []
    supp = []
    scenarios = []
    ix = memmap("curve_test")
    y = memmap("y")[ix]
    use = y >= 0
    y = y[use]
    for name in names:
        qc = config("validation_" + name)
        qa.append(
            [
                lb[name],
                f"{qc['n']:,}",
                str(qc["near"]),
                f"{qc['mx']:.3g}",
                str(qc["changes"]),
                "Reference preprocessing throughout"
                if qc["mx"] >= 2e-5
                else "Reference preprocessing near threshold",
            ]
        )
        u = config("curvecfg_" + name)
        P = memmap("curve_" + name).astype(float)
        assert P.shape == (22441, 16) and np.isfinite(P).all() and [int(x) for x in u] == sizes
        val = np.stack([estimate(p[use], y)(np.ones(len(y))) for p in P.T])
        tr = []
        rs = []
        replacement = config("stress_" + name)["dev"]
        supp.append([lb[name]] + [f"{100 * v:.2f}%" for v in replacement])
        for i, (size, item) in enumerate(u.items()):
            sl = val[3 * i : 3 * i + 3]
            assert len(sl) == len(item["draws"])
            au, se = sl[:, 0], sl[:, 3]
            d = np.array([100 * item["dev"], max(abs(au - val[-1, 0])), max(abs(se - val[-1, 3]))])
            tr.append(d)
            ok = bool(np.all(d <= [2, 0.002, 0.5]))
            x, m, z = item["pr"]

            def span(v, k):
                return f"{np.min(v):.{k}f}–{np.max(v):.{k}f}" if len(v) > 1 else f"{v[0]:.{k}f}"

            rows.append(
                [
                    lb[name],
                    size,
                    f"{m:.4f} [{x:.4f}, {z:.4f}]",
                    f"{d[0]:.2f}%",
                    span(au, 5),
                    span(se, 2),
                    f"{d[1]:.5f}",
                    f"{d[2]:.3f}",
                    ("Reference" if i == 5 else "Within bounds" if ok else "Outside bounds"),
                ]
            )
            for row, conf, tag in zip(
                sl, item["draws"], (["P5", "P50", "P95"] if i < 5 else ["Reference"])
            ):
                scenarios.append(
                    [
                        lb[name],
                        size,
                        tag,
                        f"{conf['scale']:.6f}",
                        len(conf["peaks_hz"]),
                        f"{row[0]:.6f}",
                        f"{row[1]:.5f}",
                        f"{row[2]:.5f}",
                        f"{row[3]:.3f}",
                        f"{row[4]:.3f}",
                    ]
                )
            rs.append(ok)
        choice = next((sizes[i] for i in range(5) if all(rs[i:])), None)
        choices.append(choice)
        tracks.append(tr)

    return dict(
        by_size=rows,
        minimum=choices,
        errors=np.array(tracks),
        verification=qa,
        replacement=supp,
        configurations=scenarios,
    )


def matrix():
    same = total = mx = near = 0
    tab = []
    cell = []
    counts = []
    for i, src in enumerate(names):
        for j, dst in enumerate(names):
            a, b = memmap("matrix_" + dst + "_" + src).astype(float).T
            n = len(a)
            h = memmap(dst + "_hold")
            assert len(h) == n and np.isfinite(a + b).all()
            loc = memmap("matrix_" + dst + "_" + dst)[:, 1].astype(float)
            orig = memmap(dst + "_orig")[h, 0].astype(float)
            flip = diff(a, b)
            changed = diff(loc, b)
            same += flip
            total += n
            z = abs(a - b).max()
            mx = max(mx, z)
            near += int(np.sum((a == np.float32(0.197)) | (b == np.float32(0.197))))
            row = [
                lb[src],
                lb[dst],
                f"{n:,}",
                f"{flip:,}",
                f"{z:.2g}",
                f"{np.mean(b >= C):.2%}",
                pct(changed, n),
                arm(loc, b)[2],
                pct(diff(orig, b), n),
            ]
            tab.append(row)
            cell.append((i, j, changed / n, flip, n))
            if j == 0:
                counts.append(changed)

    return dict(rows=tab, flips=same, total=total, max_difference=mx, near=near)


def technical():
    stats = []
    ptb = []
    n = 0
    flipped = 0
    ratios = []
    orig = {t: np.asarray(memmap(t + "_orig"), float) for t in names}
    for i, t in enumerate(names):
        a, b, c = orig[t].T
        assert len(a) == len(memmap(t + "_id")) and np.isfinite(a + b + c).all()
        n += len(a)
        flipped += diff(a, c)
        if t == "ptb":
            u = memmap("ptb_id")
        v = 100 * diff(a, c) / len(a)
        ratios.append(f"{v:.2f}%")
        for j, (c2, label, color) in enumerate(
            [(b, "256", "#55748c"), (c, "Singleton", "#a94228")]
        ):
            r = arm(a, c2)
            if t == "ptb":
                r[1] = cluster(cmpflag(a, c2), u)
            stats.append(
                [
                    lb[t] + " · " + label,
                    f"{int((a >= C).sum()):,} / {int((c2 >= C).sum()):,}",
                    *r[:3],
                    *r[3:6],
                ]
            )
        if t == "ptb":
            dev = memmap("ptb_device")
            assert set(dev) == set(range(11))
            for tag, m in [
                ("AT-6", dev < 7),
                ("AT-60", dev == 7),
                ("CS-12", (dev == 8) | (dev == 9)),
                ("CS100", dev == 10),
            ]:
                flips = cmpflag(a[m], c[m])
                ptb.append(
                    [
                        tag,
                        f"{len(np.unique(u[m])):,}",
                        pct(diff(a[m], b[m]), int(m.sum())),
                        pct(int(flips.sum()), int(m.sum())),
                        cluster(flips, u[m]),
                        arm(a[m], c[m])[2],
                    ]
                )
    return dict(sites=stats, devices=ptb)


def screening_summaries():
    k, rows, z, y = read()
    withfix(z, results("ablate", k))
    pairs = profiles(k, rows, z, y, True)
    flow = []
    a = z["sl"] >= C
    b = z["single"] >= C
    for label, u in [
        ("low", y == 1),
        ("other", y == 0),
        ("indeterminate", y < 0),
        ("classifiable", y >= 0),
        ("all", y < 2),
    ]:
        r = [
            label,
            int(u.sum()),
            int((u & a).sum()),
            int((u & b).sum()),
            int((u & a & ~b).sum()),
            int((u & ~a & b).sum()),
        ]
        if label in ("low", "other", "classifiable"):
            r.extend([int((u & (a == y) & (b != y)).sum()), int((u & (a != y) & (b == y)).sum())])
        flow.append(r)
    a = z["A"] >= C
    n = [int(np.sum(a != (z[f] >= C))) for f in ("S", "F", "SF")]
    scale = (n[0] + n[2] - n[1]) / 2
    interactions = z["SF"] - z["S"] - z["F"] + z["A"]
    return dict(
        flow=flow,
        components=n,
        attribution=[scale, n[2] - scale],
        mean_interaction=np.abs(interactions).mean(),
        maximum_interaction=np.abs(interactions).max(),
        profiles=[list(v) for v in pairs if min(v[2], v[6], *v[-1][:2]) >= 10],
    )


if __name__ == "__main__":
    write("site_technical", technical())
    write("transfer_matrix", matrix())
    write("reference_sizes", summary())
    write("classification", screening_summaries())
''',
    'validation/speed.py': r'''from pathlib import Path
import sys, os

sys.path[:0] = [str(Path(__file__).parent / "ort"), str(Path(__file__).parent.parent / "screening")]
from screening_io import (
    FrozenPair,
    audit,
    base,
    exists as exists,
    get as get,
    hashlib as hashlib,
    json as json,
    load as load,
    mode_masks as mode_masks,
    np,
    put as put,
    ref_flag as ref_flag,
    screen as screen,
    screened as screened,
    sp as sp,
    time,
)

d = base / "validation_results"


def export(model, path):
    import torch

    with torch.inference_mode():
        torch.onnx.export(
            model,
            torch.zeros(4, 12, 2500),
            str(path),
            opset_version=18,
            input_names=["x"],
            output_names=["y"],
            dynamic_axes={"x": {0: "b"}, "y": {0: "b"}},
            dynamo=False,
        )


def session(path, n=2):
    import onnxruntime as ort

    opt = ort.SessionOptions()
    opt.intra_op_num_threads = n
    opt.inter_op_num_threads = 1
    opt.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return ort.InferenceSession(str(path), opt, providers=["CPUExecutionProvider"])


def score(net, x):
    from scipy.special import expit

    return expit(
        net.run(None, {"x": np.ascontiguousarray(x, dtype=np.float32) * np.float32(1 / 0.0048)})[0][
            :, 0
        ]
    )


if __name__ == "__main__":
    m = FrozenPair("cpu", threads=2)
    path = d / "sl.onnx"
    export(m.sl, path)
    x = np.random.default_rng(1).normal(size=(32, 12, 2500)).astype("float32") * 0.05
    with m.torch.inference_mode():
        ref = m._sl_forward(x)
    for n in [1, 2, 4]:
        net = session(path, n)
        audit(("ref", n, float(max(abs(score(net, x) - ref)))))
        for b in (1, 32):
            t = time.time()
            for _ in range(8):
                score(net, x[:b])
            audit((n, b, round((time.time() - t) * 1000 / 8 / b, 3)))
''',
    'validation/stats_inference.py': r'''"""Post hoc paired inference for threshold deployment on the fixed US screening cohort."""

from pathlib import Path
import os, sys, hashlib, time

for v in ("OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "screening"))
from performance import read, results, withfix, estimate, calibration, ref_flag, C, load
from reliability import solver
import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm, binomtest

U = norm.ppf(0.975)
SEED = 2026123001
B = 5000
ROOT = Path(os.environ["MIMIC_ROOT"]) / "validation_results"
SOURCES = ["ptb", "shaoxing", "ningbo"]
T = np.sort(np.r_[np.arange(5, 41) / 100, C])
CUTIDX = np.flatnonzero(T == C)[0]
ODDS = T / (1 - T)


def audit(*args):
    print(time.strftime("%H:%M:%S"), *args, flush=True)


def tango(gain, loss, n):
    """Score inversion for paired risk difference. Return rate units, not percentage points.
    Under H0(D=d), let q=P(discordant), with cell probabilities (q+d)/2,(q-d)/2,1-q.
    Solve the restricted multinomial likelihood for q, including its boundaries.
    """
    assert n > 0 and min(gain, loss) >= 0 and gain + loss <= n
    obs = (gain - loss) / n

    def z(d):
        frac = (gain + loss) / n
        a = frac + obs * d
        b = obs * d - (1 - frac) * d * d
        q = min(1.0, max(abs(d), 0.5 * (a + np.sqrt(max(0.0, a * a - 4 * b)))))
        return (obs - d) * np.sqrt(n / max(q - d * d, 1.0e-32))

    lower = brentq(lambda d: z(d) - U, -1.0, obs) if obs > -1 else -1.0
    upper = brentq(lambda d: z(d) + U, obs, 1.0) if obs < 1 else 1.0
    return np.array([obs, lower, upper]), z


def auc_components(p, y):
    """DeLong placements, half credit for tied scores."""
    t = p[y == 1]
    f = p[y == 0]

    def places(a, b):
        a = np.sort(a)
        return (np.searchsorted(a, b, "left") + np.searchsorted(a, b, "right")) / (2.0 * len(a))

    v10 = places(f, t)
    v01 = 1.0 - places(t, f)
    assert abs(v10.mean() - v01.mean()) < 1.0e-10
    return v10, v01


def delong(y, p0, p1):
    u0, v0 = auc_components(p0, y)
    u1, v1 = auc_components(p1, y)
    a, b = u1 - u0, v1 - v0
    d = a.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return np.array([d, d - U * se, d + U * se]), lambda d0: (d - d0) / max(se, 1.0e-30)


def binary(y, p0, p1, tag):
    yes = y == 1
    incl = {"sens": yes, "spec": ~yes, "error": np.ones(len(yes), bool)}[tag]
    a = ((p0 >= C) == yes)[incl]
    b = ((p1 >= C) == yes)[incl]
    pos = (~a & b).sum()
    neg = (a & ~b).sum()
    if tag == "error":
        pos, neg = neg, pos
    ci, z = tango(pos, neg, len(a))
    m = binomtest(pos, pos + neg, 0.5, alternative="two-sided").pvalue if pos + neg else 1.0
    return int(pos), int(neg), len(a), ci, z, m


def dca(p, y):
    """Weighted net benefit in units of TP equivalents per 1000; no local refitting."""
    idx = np.searchsorted(T, p, "right")

    def calc(w):
        n = w.sum()
        p = w * y

        def counts(v):
            return np.bincount(idx, weights=v, minlength=len(T) + 1)[1:][::-1].cumsum()[::-1]

        tp = counts(p)
        fp = counts(w - p)
        fixed = (tp[CUTIDX] - fp[CUTIDX] * ODDS) * (1000 / n)
        recut = (tp - fp * ODDS) * (1000 / n)
        return np.stack((fixed, recut))

    return calc


def paired(p, y, reps=B, dca_on=False):
    """Bootstrap all paired scores with common patient draws and refit each logistic calibration."""
    assert p.shape[1] == len(y) and np.isfinite(p).all() and p.min() >= 0 and p.max() <= 1
    assert set(y) == {0, 1}
    n = len(y)
    fn = [estimate(q, y) for q in p]
    fit = [solver(q, y) for q in p]
    err = np.array([((q >= C) != y).astype(float) for q in p])
    net = [dca(q, y) for q in p] if dca_on else []

    def assess(w):
        out = []
        for j in range(len(p)):
            auc, ap, b, s1, s0 = fn[j](w)
            a, c, off = fit[j](w)
            out.append(
                [
                    auc,
                    ap,
                    b,
                    s1 / 100,
                    s0 / 100,
                    err[j] @ w / n,
                    a,
                    c,
                    off,
                    abs(a),
                    abs(c - 1),
                    abs(off),
                ]
            )
        return np.asarray(out)

    ones = np.ones(n)
    point = assess(ones)
    assert np.allclose(point[:, 6:9], np.stack([calibration(q, y) for q in p]), atol=1e-8)
    curve = np.stack([f(ones) for f in net]) if dca_on else None
    rng = np.random.default_rng(SEED)
    sims = np.empty((reps, *point.shape))
    if dca_on:
        ds = np.empty((reps, *curve.shape))
    for j in range(reps):
        ix = rng.integers(n, size=n)
        w = np.bincount(ix, minlength=n).astype(float)
        sims[j] = assess(w)
        if dca_on:
            ds[j] = np.stack([f(w) for f in net])
        if j < 2:
            np.testing.assert_allclose(
                sims[j, :, 6:9], [calibration(q[ix], y[ix]) for q in p], atol=1.0e-7
            )
        if (j + 1) % 1000 == 0:
            audit("paired bootstrap", j + 1)

    def intervals(a, b):
        v = np.percentile(b - b[:, 0:1], [2.5, 97.5], axis=0)
        return np.stack([a - a[:1], *v], axis=-1)

    return dict(
        point=point,
        ci=intervals(point, sims),
        curve=curve,
        dci=intervals(curve, ds) if dca_on else None,
        gainci=intervals(curve[1:], ds[:, 1:])[1] if dca_on else None,
    )


def inputs(transfer=False):
    k, rows, z, y = read()
    hold = np.array([not ref_flag(i) for i in k])
    assert hold.sum() == 22452 and sum(y[hold] >= 0) == 21910
    h = y[hold]
    valid = h >= 0
    if transfer:
        assert np.array_equal(np.load(ROOT / "mimic_id.npy"), [int(i[0]) for i in k])
        assert np.array_equal(np.load(ROOT / "mimic_hold.npy"), np.flatnonzero(hold))
        assert np.array_equal(np.load(ROOT / "y.npy"), y)
        scores = {"sl": z["sl"][hold]}
        for name in SOURCES:
            a = np.load(ROOT / ("mimic_" + name + ".npy"), allow_pickle=False)
            assert np.array_equal(a, np.load(ROOT / ("matrix_mimic_" + name + ".npy"))[:, 1])
            assert a.shape == (22452,) and a.dtype.kind == "f" and np.isfinite(a).all()
            scores[name] = a.astype(float)
    else:
        withfix(z, results("ablate", k))
        scores = {s: z[s][hold] for s in ("sl", "single", "locked_single")}
        assert np.all((z["locked_batch"][hold] >= C) == (scores["locked_single"] >= C))
    return (
        k,
        rows,
        z,
        y,
        hold,
        scores,
        valid,
        h[valid],
        np.stack([q[valid] for q in scores.values()]),
    )


def smoke():
    x = np.array([1, 0, 0, 0, 1, 1, 0, 1])
    p = np.array([0.5, 0.1, 0.2, 0.2, 0.9, 0.1, 0.4, 0.6])
    q = np.array([0.4, 0.1, 0.1, 0.1, 0.8, 0.5, 0.1, 0.5])

    def brute(a):
        return np.array([[0.5 * (int(u > v) + int(u >= v)) for v in a[x == 0]] for u in a[x == 1]])

    d = brute(q) - brute(p)
    se = np.sqrt(sum(np.var(d.mean(axis=i), ddof=1) / d.shape[1 - i] for i in (0, 1)))
    np.testing.assert_allclose(delong(x, p, q)[0], d.mean() + se * np.array([0, -U, U]))
    for i, j in [(1, 0), (90, 50), (66, 30), (0, 0)]:
        ci, z = tango(i, j, 150)
        assert abs(z(ci[1]) - U) < 1.0e-6 and abs(z(ci[2]) + U) < 1.0e-6
        np.testing.assert_allclose(ci, -tango(j, i, 150)[0][[0, 2, 1]], atol=1.0e-10)
    a = dca(p, x)(np.ones(len(x)))
    for j, t in enumerate(T):
        for k, b in enumerate((C, t)):
            y = p >= b
            assert (
                abs(a[k, j] - 1000 * ((y & x).sum() - (y & (1 - x)).sum() * t / (1 - t)) / len(x))
                < 1e-8
            )
    return True


def calculate(transfer=False):
    smoke()
    *_, yt, p = inputs(transfer)
    ans = paired(p, yt, dca_on=not transfer)
    out = {k: v for k, v in ans.items() if v is not None}
    for j, q in enumerate(p[1:], 1):
        assert abs(delong(yt, p[0], q)[0][0] - out["ci"][j, 0, 0]) < 1e-8
        for n, t in enumerate(["sens", "spec", "error"], 3):
            assert abs(binary(yt, p[0], q, t)[3][0] - out["ci"][j, n, 0]) < 1e-8
    ROOT.mkdir(exist_ok=True)
    out["digest"] = np.array(hashlib.sha256(yt.tobytes() + p.tobytes()).hexdigest())
    np.savez(ROOT / ("stats_transfer.npz" if transfer else "stats_primary.npz"), **out)
    audit("completed paired statistics")


if __name__ == "__main__":
    calculate("--transfer" in sys.argv)
''',
    'validation/stats_profiles.py': r'''"""Exploratory effect descriptions, one screening ECG per patient."""

from stats_inference import C, ROOT, U, np, read, ref_flag, results, tango


def wilson(k, n):
    p = k / n
    a = 1 + U * U / n
    return np.array(
        [
            p,
            (p + U * U / (2 * n) - U * np.sqrt((p * (1 - p) + U * U / (4 * n)) / n)) / a,
            (p + U * U / (2 * n) + U * np.sqrt((p * (1 - p) + U * U / (4 * n)) / n)) / a,
        ]
    )


def profiles(k, rows, z, y, repairs=False):
    q = np.asarray(results("qrs", k), float)
    a = z["sl"] >= C
    b = z["single"] >= C
    t = a != b
    assert len(rows) == 24941 and t.sum() == 1808
    n = len(k)

    def field(name):
        return np.array([r[name] for r in rows], float)

    age = field("age")
    site = np.array([r["ecgsite"] for r in rows])
    bins = []

    def add(g, s, u):
        if np.any(u):
            bins.append((g, s, u))

    add("Overall", "All", np.ones(n, dtype=bool))
    for v, label in [
        ("ICU", "ICU"),
        ("ED", "Emergency"),
        ("ward", "Ward"),
        ("unlinked", "Unlinked"),
    ]:
        add("ECG setting", label, site == v)
    for col, name in [(0, "Lead I"), (1, "Mean limb amplitude")]:
        v = q[:, col]
        u = np.isfinite(v)
        bounds = np.quantile(v[u], [0.25, 0.5, 0.75])
        code = np.searchsorted(bounds, v, side="right")
        for j, lab in enumerate(
            [
                f"Q1 <{bounds[0]:.4f}",
                f"Q2 [{bounds[0]:.4f},{bounds[1]:.4f})",
                f"Q3 [{bounds[1]:.4f},{bounds[2]:.4f})",
                f"Q4 ≥{bounds[2]:.4f}",
            ]
        ):
            add(name, lab, u & (code == j))
        add(name, "Unavailable", ~u)
    for col, name in [(0, "Low lead I amplitude"), (2, "All six limb leads low")]:
        v = q[:, col]
        u = np.isfinite(v)
        add(name, "Yes", v < 0.5)
        add(name, "No", v >= 0.5)
        add(name, "Unavailable", ~u)
    for f, name in [
        ("af", "Machine AF or flutter"),
        ("af_only", "Machine AF"),
        ("paced", "Machine pacing"),
        ("female", "Sex"),
    ]:
        v = np.load(ROOT / "af_only.npy") if f == "af_only" else field(f)
        add(name, "Yes" if f != "female" else "Female", v == 1)
        add(name, "No" if f != "female" else "Male", v == 0)
        add(name, "Missing", ~np.isfinite(v))
    for lo, hi, name in [(0, 50, "<50"), (50, 65, "50–64"), (65, 80, "65–79"), (80, 999, "≥80")]:
        add("Age (years)", name, (age >= lo) & (age < hi))
    for g in set(b[0] for b in bins):
        assert np.all(np.sum([u for h, _, u in bins if g == h], axis=0) == 1)
    out = []
    if repairs:
        hold = np.array([not ref_flag(i) for i in k])
        locked = z["locked_single"] >= C
    for g, s, u in bins:
        minus = int((u & a & ~b).sum())
        plus = int((u & ~a & b).sum())
        e = u & (y >= 0)
        n = int(u.sum())
        m = int(e.sum())
        loss = int((e & t & (a == y)).sum())
        gain = int((e & t & (b == y)).sum())
        fn = int(np.sum((u & (y == 1) & a & ~b)) - (u & (y == 1) & ~a & b).sum())
        fp = int(np.sum((u & (y == 0) & ~a & b)) - (u & (y == 0) & a & ~b).sum())
        assert fn + fp == loss - gain
        lo = u & (y == 1)
        hi = u & (y == 0)
        extra = (
            lo.sum(),
            hi.sum(),
            (lo & ~a).sum(),
            (lo & ~b).sum(),
            (hi & a).sum(),
            (hi & b).sum(),
        )
        if repairs:
            rep = []
            for flag in [lo, hi]:
                subset = flag & hold
                change = locked != a
                new = int((subset & change & (a == y)).sum())
                fixed = int((subset & change & (locked == y)).sum())
                rep.extend(
                    (
                        subset.sum(),
                        tango(new, fixed, subset.sum())[0] * 100 if subset.sum() > 0 else None,
                    )
                )
            extra += tuple(rep)
        out.append(
            (
                g,
                s,
                n,
                minus,
                plus,
                wilson(minus + plus, n) * 100,
                m,
                loss,
                gain,
                fn,
                fp,
                tango(loss, gain, m)[0] * 1000 if m > 0 else None,
                extra,
            )
        )
    assert sum(out[0][9:11]) == 195
    return out


if __name__ == "__main__":
    k, rows, z, y = read()
    for g, s, n, minus, plus, f, m, l, w, fn, fp, ci, meta in profiles(k, rows, z, y):
        if min(n, m, *meta[:2]) < 10:
            continue
        print(
            g,
            s,
            n,
            round(f[0], 2),
            m,
            l,
            w,
            fn,
            fp,
            l - w,
            ci.round(2),
            np.round([100 * fn / meta[0], 100 * fp / meta[1]], 2),
        )
''',
    'verify_package.py': r'''"""Compare the pristine distribution with its SHA-256 manifest."""

from pathlib import Path
import hashlib
import re

root = Path(__file__).resolve().parent
manifest = root / "SHA256SUMS.txt"
expected = {}
for row in manifest.read_text("ascii").splitlines():
    digest, name = row.split("  ", 1)
    item = (root / name).resolve()
    if not re.fullmatch("[0-9a-f]{64}", digest) or not item.is_relative_to(root):
        raise ValueError("Malformed manifest")
    if name in expected or item.relative_to(root).as_posix() != name:
        raise ValueError("Duplicate or invalid member")
    expected[name] = digest
actual = {
    p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in root.rglob("*")
    if p.is_file() and p != manifest and p.relative_to(root).parts[0] != ".git"
}
if actual != expected:
    changed = sorted(k for k in set(actual) | set(expected) if actual.get(k) != expected.get(k))
    raise SystemExit("Missing, added or changed files: " + ", ".join(changed))
print(f"Verified {len(actual)} files.")
''',
    'SHA256SUMS.txt': r'''d60f352d0db1404c70afb4bb8b2ca3fd1c610572aa40720e8a0b7baa7885418c  .gitattributes
4a3ad30b3f3f299af036bfc74f1c35ff12b59e061ce66435b709dfea9d28e7d0  .gitignore
5f3678d54ac894b14b7678aa146aeb38f45f805cbd919f3cf5741188d8d0d73c  .zenodo.json
ff5f8990e4218833ffe95660787b06621debdd037802d1fe6271d351710dc481  LICENSE
32a2c517745169f4eaa7ab05236cc9c85e0aa82b3e84b980ece43c7db64bda4b  METHODS.md
b4bb7a7007decc1789c9a1c77923b8b0597a2d01ff6937a766e22babb9e21e54  NOTICE.md
41b40bf2827bff169a6d4700b1b6b66df6f545325dcd2deae5caffa9249e38c2  README.md
e011575fc69cb719c3cdd0c03fdc85b37ad2950a1eac683c1e9046580e527e32  RUNBOOK.md
0541dff8b8b7e52151523820c5b79fe2ba7620e245032c04b1b79abdabce35c5  acceptance/README.md
c44170a57ed11e9cb7a4ae0e2480841c3eb6b6ec8ed74fcddc0000e40a8e3b58  acceptance/acceptance.py
c026611f9311b10e6cb6878c58f715c1f81d359856d0e25e116fb7be6ebd4b45  acceptance/test_acceptance.py
36863730f01a258d3eb7ac4c0747c76cb94bf53c3ca726acc415078d0d0774ea  check_methods.py
ae625013f38311668698768e39078ae20760956b3eef879d8f6da48f9ec1ada8  cohort/clinical_records.py
6dcafdfe766580c495c81b155adf17604af5f92d0e7d91f1d0c373cfd6b1dc6e  cohort/cohort.py
df5525a8141d8a53d9f3eb5706a1b20bc245cfd201df394d128ba17888270451  cohort/fetch.py
a46839891ec8e758a47d0dc7c418ef38e69369ab6ffd7a3f7a6dd6bcfbcddf3a  cohort/models/__init__.py
44fb1d9a08157a46d51afc806e16774fb993d55554373ec2ed82170f12a6b56c  cohort/models/frozen.py
4ba96a968aafefadf6e7172aa56d55d8e512b9653359a1f3a6e485a9fbd1ce18  cohort/models/prepare.py
4451504fdcffe29ba7f221c8742e9005dd6acdae38f5b2e719bd1c5dd7f9db92  cohort/models/sources.json
fd75a5508efcd9fef1418a07b9b238ed8ff343edc76a8e50e0e50cdb2814bbe1  cohort/models/spectral.py
ecb90343d219fb023af8c89bc1194eb6c62e4420e0e9ffb7572fdeded22c921f  cohort/models/synthetic.py
872a55f95e4bdfc273f5a50237d407e5f147e439e494093a42d4813b734996d7  cohort/repair.py
5c642b685a030eaf19b6729032f74fd8ae34df8c84da66a165a7a91a7123ce46  cohort/signals.py
07f6dcbeb4126aae63d7a6dd30bba059ea171012891b80be31e5f93a489785a7  cohort/streamqc.py
dc4cf82024a52acd5acaae5dbc55e1cd85fc3fa97a21d0847cde95ed1acb8102  cohort/zip_target.py
16aed0390bcad935143ff6ee3ef1540baac03b0b9586876f4d6f43cb5c8eb602  comparison/classification_checks.py
1608c2d59eab19ac431fc8f6c1f798ae97e7346f2efe537a9604366c07b20bd2  comparison/components.py
9a3a8fffd50768e538780ea2f00eb77d96e85cd16b2c211663fe0e254092237c  comparison/dependencies.txt
3f4d0cbe3f73ba0d7d5c379273a0fd5620e7e1c36f21e13d5713c59e3f1d8bb8  comparison/disparities.py
ff609f1f8bb967442ba9ac1b902a0fd5df26b6f51d09aad2916f653dcc265137  comparison/groups.py
ee1dbe5cd464737bbd83461643e24b891ab324fda3f548e29bb5f15199705e9d  comparison/paired_diagnoses.py
1c729ee305049cbb0bd2090f6596b465a305af5f771811e708274f6dbeb96741  comparison/sources.py
bf3b32b4714d9dd694ab0e1acf93c8fe0cf82e04e2d2336c10a33b121edfe87e  comparison/transformer.py
3b537bbb9071afaf6359a7a831e1ec5b0eaf9e950e1482d958b680b5014766db  comparison/verify_encoder.py
4566032695f8c548a7f7369ac2c60b6bc8151ae8c3f9cf9687f3e77fd1d9a494  comparison/weights.py
4c1ccbb997764da7f90c25defa24e451b8f58c0cc48a243241d8a554e0583287  diagnoses/additional_tests.py
bf9ecea9bc00041ed439018b80fc8bf47779118ca6297a577e8f68a65c02f775  diagnoses/check77.py
bd9a8cc262256ca53f134de4bc4eade19bdf0b5788071727fc7f4d329ba587be  diagnoses/companion_batches.py
4976460e10269e31881a3a2f7ac4ce5921269568678131f86ec212a75b17c2c0  diagnoses/companion_limit.py
513f263e98510d1a72a1b1be10aa7dfbfa914445e4134c8feb7035df80407d40  diagnoses/composition.py
a0f6d4d8f5e944aeb04ff89c15d18f70381c43b6b056be0b5f398496b792bb93  diagnoses/hypertrophy.py
4b4bb96937e5364bca89b23d39c31c9f968535fcc98fbbd921164143ca4d777b  diagnoses/l77_analysis.py
cdd30a794ac46efd0518eb6a5491a0c2da55ef4c5a8401f246b029ef59fadde8  diagnoses/l77_extract.py
98450e1e08f5b915e61fcd66cb7e5ff48eec3e09997c41f836fcdaf9556edc0a  diagnoses/local_cache.py
fc157c3739c2c890c83ccee0e633316b23b24f33a8b77483cc44eb127094281a  diagnoses/outcome.py
da8b93d5fd89f87c0dce5d06ddfc3e77c0ab9a45a12ea67163296a9c6e202926  diagnoses/paired_full.py
3985f31e7fa662b1553c08449ac4c964876600a5936d6f239c0690c8ac1e9962  diagnoses/preprocessing.py
04f0c40f0e128590a1ce3b3ab7809f425b987e76f1e94e3fc74dd261f9a281ea  diagnoses/recheck_pairs.py
e1bb2d3479f53a6a1f128727060fb9020eb473f2ae4288269e76b626d0f79856  diagnoses/single_record.py
347a4537fbd8f95791576b4c5ed9962510254d29aac0f0032ae5b20f2e10cb8e  diagnoses/supervised.py
45e092ee515671cdfb554597e37930d17c76e8587a8d3df268b3c0124e5e043a  diagnoses/transfer.py
7467c79524c3d71dfc48eae86520d448d27939e59bebf25d7991abb53e41acf6  repositories/verify_sources.py
710a93c1f58910c845a4bbba281b4d97f0fbecb4f22294c0ff82a67439e68b96  repositories/versions.json
9f30070d1ec081e6eb13f2393c91e81a534f8d152432173f96ee552486d2b438  requirements.txt
8cf2b9b74f973b578af0d2d6c18bf1a89ba55076823817115a18399b0b951e08  screening/factorial.py
40fa1dbfcd2d71232a1e7483e14da7a7956969efe0e1e39f99815bb5d810ea06  screening/mix_test.py
58d9afcf140e40b7d01138e90a1fc52f335fbbcf4788b68c46ed476159311b1b  screening/performance.py
f070ad97f45eeb163da3d0c5a3dc7d477b6695743edec944e3aad3853fe8e460  screening/portrait.py
529d81fa44af29db39ab1f4a2e6355813b698d137779bbbbf20334bd47355ea2  screening/reliability.py
bf843c8651dc5b33d9968179f6b42a98fe446b9a4f48335218445a675739b154  screening/screening_io.py
f9f88d8f54c59c7274c06d5ef027fb2f914f6c31f6755d06ff152dc0d2671796  survival_example/checks.py
5b5cd52547b3020bf216ddd00b60b52cb1a15054e68ed10766d8bfc23e0c9429  survival_example/layout.R
86aa7971436c84df67b26234750fcd48ccef457ca39237b11a1383419de3a87b  survival_example/prediction.py
e723f9b69bff6f1d81648a71b063f372471634a2057618ebf86412339d338b06  survival_example/replay.py
5ce86031c5a92d6dc16136e461adc4fef5b24bef7b9a630006a56b12fb671101  survival_example/resource_limits.py
88c16fa0228fd815f8f845a4fe1d56d7a53679258788dcbe5acf9be1a0759dbc  survival_example/runtime_cpu.py
79ae87184cf896aed447760cc55edb645a4f6e3e33eddf7cc209d2d16a4a6cae  survival_example/singletons.py
3d0c6b05fd5dd5061e68c98a118c75250ea8a95a76ce52ed26eeba6f49176a7e  survival_example/survival.py
d13cbe4ab97368b6f9d67cb815b3d43a271a8da0417bdf174550b8f9b67a38f7  validation/baseline.py
323b8abbea114896d2c3dababa1702fa9860e1cfa5ddd701a0d9686006d48452  validation/check_fixed.py
8c2878cef0b0fd4ab9fa0a864b043df8527e5a676fb5f00a334252f161d83a7d  validation/download_gpu.py
ef121a09e9cad4a4ad3275625a964ce540a7f828563886278638635a43b04d57  validation/duplicate_check.py
1b58f35e729176ab9394b3f2b02b0f253273478850b8160b65d8d571166c7924  validation/engine.py
519b0671ff5dba1d3027c6ee46373126e513ee0a04f6532677dbee6b4bd8a73b  validation/execute.py
44fc2bd6faa8dc1ace8e71b9d8259095c11abaf8b8eab7dd3062a68714136447  validation/full_blocks.py
f72d89c7e4fc6769289dccc66321e57fc4ae094b02e67a92c6e4921a37dbd1ac  validation/full_challenge.py
89f46198e04c5c22a178b0bddec96682abac3e01267a8d83c0e321cc1c88b3fb  validation/full_cross.py
72174ad99836f7b9bbfb8870196a3f222ac396f767dd25cfba19f2016b5b1b82  validation/full_fetch.py
2481fd398b1efcd937513f5e8071ffdd072cdc5f14179ac262a1d84a5a221a08  validation/full_qc.py
28336785778051421f6b3d966aa385d6d4bf19c9ad1ada17a2173a7d2d28c5ae  validation/gpu_curve.py
134a708c753cccbb2a18f69ce6c399431355da2f98424f12c2103f7dff78e60e  validation/head_metrics.py
b85eab6822423b5098825a21b7bedb9a98388ef26d70de32e16bf0fa8f738a41  validation/heads_eval.py
45cb1347862938ea57aa179815e3d5405ea0a9be3d621e0f6ad2f8451f2783f1  validation/heads_fetch.py
0dde6a6938fac0cc1cb7cb63da0396dc30ddb26de5cb62772df3eb6d33e2467b  validation/heads_mini.py
257aff45ed8efae0f22a7360231d1577484f7bfbfb6be22b2aea64959263d7da  validation/margins.py
28d9474f2a98c3a3ad66dc0363b84bac0c2528774cb5398c66ed49644d1b7762  validation/public_signals.py
43faff1f14c6a6cf73f7c2e48cee8e9d956d35a40e4db056f5dcdd236ffadd6a  validation/reference_sets.py
8bffd9f3bca5d422ac3cb509b3c45e6c026cc2b8f94b6bff4ba81f4103764373  validation/rhythm.py
047fca9dcba0cd09624b0b2b4ea444ebfb3bbc60bf678283d0cc4c2737b9f3f7  validation/sampling.py
639bdcc66e9d41531f9efde012f43299dbf7a5a4f22b921ab4a5368a6fda0fcf  validation/site_metrics.py
6e60e0a6858b72850acf08813e52ea3c0215a93dc5399db7be3a95ac18137214  validation/speed.py
cdad1369cf3460c9cdc23602aeca812d6f77d011438876022331ebed63d4a50a  validation/stats_inference.py
9260370a18547d6f6f00099b913bd88d4112ea22edc85322dd4dc39028b5c519  validation/stats_profiles.py
b0a22c5a17b29dc9df7fff6d3b23cff0ba3db747697be2e2407ae296cf34efa1  verify_package.py
''',
}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path('ecg-consistency'))
    unpack(SOURCES, parser.parse_args().directory.resolve())
