#!/usr/bin/env python3
"""Build browsable guides from released metadata without rewriting any archive.

SOURCE_REFERENCE.md contains concise source and reuse notices. Edit scientific metadata at its
source; edit presentation here. Run from any directory after updating a release.
"""
import argparse
from pathlib import Path
import json
import re
import zipfile
import sys
import hashlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qspquest_models import Library, load_archive
from qspquest_models.availability import load_records, project_catalog, project_source_families


def read(path):
    return json.loads(path.read_text())


def cell(value):
    return str(value).replace('|', '\\|').replace('\n', ' ')


def output_identity_rows(native, model):
    """Keep returned native units and archive labels distinct in identity tables."""
    units = {row['name']: row['unit'] for row in model.get('outputs', [])}
    result = []
    for name, entry in native.get('outputs', {}).items():
        if entry.get('analyte') is None:
            continue
        target = entry['native_name']
        if target not in units:
            raise ValueError('Declared output identity names an uncomputed output: ' + name)
        result.append({'readout': name, 'analyte': entry['analyte'],
                       'compartment': entry.get('compartment'),
                       'returned_unit': units[target], 'source_label': entry.get('unit')})
    return result


SOURCE_FOOTER = '[Source and reuse terms](SOURCE_REFERENCE.md) · [Archive format](../../../tutorials/model-format.md)'


def curated_footer(card):
    """Retain manually curated scientific guidance after the generated footer."""
    for footer in [SOURCE_FOOTER, SOURCE_FOOTER.replace('Stored result evidence', 'Archive qualification record')]:
        if footer in card:
            return card.split(footer, 1)[1].strip()
    return ''


def source_only_candidate(evidence, index):
    if evidence.get('schema') != 'qspquest.models.source-preparation-evidence/v1':
        return False
    if (evidence.get('model_id') != index['model_id']
            or evidence.get('model_version') != index['model_version']
            or evidence.get('cases') != []
            or evidence.get('current_engine_qualification') != 'not_assessed'
            or evidence.get('numerical_qualification_accepted') is not False):
        raise ValueError('Source-only candidate cannot carry a qualified or mismatched execution record')
    return True


def cli_example(current, ident, version, scenario):
    if not current:
        return ['Use the checksum-pinned Python command above for this version; the CLI runs only the default version.', '']
    return ['The CLI uses the same selection (`--all-readouts` exports the complete table):', '', '```sh',
            f'python -m qspquest_models --model {ident} --model-version {version} --scenario {scenario} --csv model-example-cli.csv', '```', '']


def reader_order(lines):
    """Put the runnable workflow first and retain audit details after its limits."""
    introduction, sections = [], []
    for line in lines:
        if line.startswith('## '):
            sections.append((line, [line]))
        elif sections:
            sections[-1][1].append(line)
        else:
            introduction.append(line)
    first = ['## Run an experiment', '## Inspect a retained archive', '## Inputs and outputs', '## Interpretation and limits']
    ordered = [section for title in first for heading, section in sections if heading == title]
    ordered += [section for heading, section in sections if heading not in first]
    for section in ordered:
        if section[0] in ('## Availability and qualification', '## Output identities'):
            title = section[0].removeprefix('## ')
            introduction += ['<details>', f'<summary>{title}</summary>', ''] + section[1:] + ['</details>', '']
        else:
            introduction += section
    return introduction


def minimal_card(text):
    text = re.sub(r'<details>\s*<summary>Availability and qualification</summary>.*?</details>\s*', '', text, flags=re.S)
    text = re.sub(r'<details>\s*<summary>Output identities</summary>.*?</details>\s*', '', text, flags=re.S)
    text = re.sub(r'## What you can explore\n.*?(?=\n## |\Z)', '', text, flags=re.S)
    text = re.sub(r'### Result qualification\n.*?(?=\n## |\Z)', 'No reference result is stored for this version.\n', text, flags=re.S)
    text = re.sub(r'## Sources and technical reference\n\s*\[[^\n]+\n',
                  '## Reference\n\n[Source and reuse terms](SOURCE_REFERENCE.md) · [Archive format](../../../tutorials/model-format.md)\n', text, flags=re.S)
    return re.sub(r'\n{3,}', '\n\n', text).rstrip() + '\n'


def topic(ident):
    if ident.startswith('qspquest_cruikshank_2026_pnh_'):
        return 'Paroxysmal nocturnal hemoglobinuria'
    if any(x in ident for x in ['diffdose', 'ubi_']):
        return 'Learning and synthetic mechanisms'
    if 'aav' in ident:
        return 'Gene delivery and antibody distribution'
    if any(x in ident for x in ['adalimumab', 'infliximab', 'vedolizumab', 'ustekinumab', 'risankizumab', 'secukinumab', 'certolizumab', 'dupilumab', 'dazukibart']):
        return 'Inflammation, skin and bowel disease'
    if any(x in ident for x in ['rituximab', 'erenumab', 'alemtuzumab', 'crenezumab', 'autotac', 'ravulizumab', 'gmg']):
        return 'Neurology and immune-cell dynamics'
    if any(x in ident for x in ['adc', 'vedotin', 'loncastuximab', 'inotuzumab', 'imgn529', 'skb264', 'aide']):
        return 'Antibody–drug conjugates and immunotoxins'
    if any(x in ident for x in ['nivolumab', 'atezolizumab', 'cemiplimab', 'envafolimab', 'bevacizumab', 'panitumumab', 'ramucirumab', 'pertuzumab', 'daratumumab', 'elranatamab', 'cd3x', 'crs', 'zenocutuzumab', 'protac']):
        return 'Oncology, binding and immune mechanisms'
    return 'Other pharmacology and protein distribution'



def availability_parts(cohort):
    counts = cohort['selected_availability']
    labels = (('dynamic', 'simulate'), ('source_replay', 'replay published results'),
              ('inspection_only', 'are for inspection only'))
    return [f'{counts[key]} {text}' for key, text in labels if counts.get(key)]


def joined(parts):
    return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]


def availability_sentence(cohort):
    parts = availability_parts(cohort)
    if parts == [f"{cohort['selected_model_identities']} simulate"]:
        return 'Every model in this catalog can be simulated.'
    parts[0] = parts[0].replace(' ', ' models ', 1)
    return joined(parts) + '.'


def library_sentence(cohort):
    n = cohort['selected_model_identities']
    parts = availability_parts(cohort)
    if parts == [f'{n} simulate']:
        return f'The library contains {n} simulation models.'
    return f'The library contains {n} models: {joined(parts)}.'


DOSE_LIMIT = 50


def native_scenario_inputs(archive, index, record):
    """Summarize executable inputs in the archived request's units."""
    readable = {r['native_name']: r['readable_name'] for r in (record or {}).get('states', [])}
    inputs = {}
    for sid, path in index['native_execution']['scenarios'].items():
        regimen = json.loads(archive.read(path))['regimen']
        doses = regimen.get('administrations', [])
        summary = []
        for dose in doses[:DOSE_LIMIT]:
            delivery = dose['delivery']
            item = {'time': dose['time']['value'], 'time_unit': dose['time']['unit'],
                    'amount': dose['amount']['value'], 'unit': dose['amount']['unit'],
                    'delivery': delivery['kind'], 'target': dose['target'],
                    'target_readable_name': readable.get(dose['target'])}
            if 'duration' in delivery:
                item['duration'] = delivery['duration']
            summary.append(item)
        start, end = regimen['start'], regimen['end']
        time_range = {'start': start['value'], 'end': end['value'], 'unit': end['unit']}
        if start['unit'] != end['unit']:
            time_range['start_unit'] = start['unit']
        inputs[sid] = {'input_basis': 'native_request', 'time_range': time_range,
                       'regimen': {'administrations': len(doses), 'doses': summary,
                                   'truncated': len(doses) > DOSE_LIMIT}}
    return inputs


def source_scenario_inputs(scenario, time_unit, readable):
    """Describe the reported inputs of a scenario without a runnable request."""
    span = scenario.get('time_span') or {}
    regimen = scenario.get('dosing_regimen') or {}
    doses = regimen.get('doses', []) if isinstance(regimen, dict) else []
    summary = [{'time': dose.get('time'), 'amount': dose.get('amount', dose.get('value')),
                'unit': dose.get('unit', dose.get('value_unit')), 'delivery': dose.get('type'),
                'target': dose.get('target'), 'target_readable_name': readable.get(dose.get('target'))}
               for dose in doses[:DOSE_LIMIT]]
    return {'input_basis': 'scientific_source',
            'time_range': {'start': span.get('start'), 'end': span.get('end'), 'unit': time_unit} if span else None,
            'regimen': {'administrations': len(doses), 'doses': summary, 'truncated': len(doses) > DOSE_LIMIT}}


def scenario_metadata(row, record):
    """Describe each selected scenario and distinguish runnable inputs from source descriptions."""
    with zipfile.ZipFile(ROOT / row['archive']) as archive:
        index = json.loads(archive.read('index.json'))
        native = native_scenario_inputs(archive, index, record)
        if 'scientific/scenarios.json' not in archive.namelist():
            return [{'id': sid, 'name': None, 'purpose': None, 'kind': 'simulation',
                     'source_type': None, **inputs, 'hold_reason': None} for sid, inputs in native.items()]
        scenarios = json.loads(archive.read('scientific/scenarios.json'))
        model = json.loads(archive.read('scientific/model.json'))
    holds = read((ROOT / row['archive']).with_name('INTERCHANGE_AND_EXECUTION_HOLDS.json'))
    reasons = {h['scenario_id']: h.get('error') for h in holds.get('parser_or_preparation_holds', [])}
    unavailable = set(index.get('unavailable_scenario_ids') or []) | set(holds.get('unavailable_scenario_ids') or [])
    time_unit = scenarios.get('time_unit') or model.get('time_unit')
    source_names = {row['source_name']: row['readable_name']
                    for row in (record or {}).get('states', []) if row['source_name']}
    result = []
    for scenario in scenarios['scenarios']:
        sid = scenario['id']
        if not index['native_execution'].get('model'):
            kind = 'inspection_only'
        elif sid in row['scenario_ids']:
            kind = 'simulation'
        else:
            kind = 'held'
        if kind == 'simulation':
            inputs = native[sid]
            hold = None
        else:
            inputs = source_scenario_inputs(scenario, time_unit, source_names)
            hold = reasons.get(sid) or ('Not runnable in this version.' if sid in unavailable or kind == 'held'
                                        else 'This version contains no native execution model.')
        result.append({'id': sid, 'name': scenario.get('name'), 'purpose': scenario.get('description'),
                       'kind': kind, 'source_type': scenario.get('scenario_type'), **inputs, 'hold_reason': hold})
    return result


def build():
    records = load_records(ROOT / 'qspquest_models/availability.json')
    catalog = project_catalog(read(ROOT / 'catalog.json'), records)
    # Verify all versioned records before replacing the generated catalog.
    for record in records.values():
        archive = ROOT / 'models' / record.model_id / record.archive_version / 'model.omex'
        load_archive(archive, expected_sha256=record.archive_sha256, availability_record=record)
        if record.evidence_id != 'sha256:' + hashlib.sha256(archive.with_name('evidence.json').read_bytes()).hexdigest():
            raise ValueError('Availability evidence digest mismatch: ' + record.model_id)
    for row in catalog['models']:
        reproduction = read((ROOT / row['archive']).with_name('SOURCE_REPRODUCTION.json'))
        interpretation = reproduction.get('source_interpretations')
        if interpretation is not None:
            from qspquest_models import _source_interpretations
            row['source_interpretations'] = _source_interpretations(interpretation, row['id'], row['version'], row['omex_sha256'])
            row['limitations'] = 'Lymph binding uses local lymph coordinates rather than the plasma coordinates printed in supplementary equations 134-136 (page 32). This disclosed source interpretation is archive-bound in source_interpretations; author-code and physical-unit qualification remain open.'
        else:
            row.pop('source_interpretations', None)
        barrier = reproduction.get("barrier_parameters")
        if barrier:
            row["parameter_effects"] = barrier["parameters"]
            row["limitations"] = row.get("limitations", "") + " " + barrier["description"] + " " + barrier["limits"]
    discovery = read(ROOT / 'qspquest_models/discovery.json')['models']
    if set(discovery) != {row['id'] for row in catalog['models']}:
        raise ValueError('Discovery records and catalog model identities differ')
    # Preset metadata is kept beside the catalog: the engine bounds catalog.json at 1 MB.
    presets = {'schema': 'qspquest.models.scenario-metadata/v1', 'models': {}}
    for row in catalog['models']:
        parameters = (ROOT / row['archive']).with_name('parameters.json')
        record = read(parameters) if parameters.is_file() else None
        row['discovery'] = discovery[row['id']]
        row.pop('scenarios', None)
        presets['models'][row['id']] = {'version': row['version'], 'archive_sha256': row['omex_sha256'],
                                        'scenarios': scenario_metadata(row, record)}
    (ROOT / 'qspquest_models/scenarios.json').write_text(json.dumps(presets, indent=1, ensure_ascii=False) + '\n')
    source_catalog = project_source_families(read(ROOT / 'source-catalog.json'), catalog)
    (ROOT / 'catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    (ROOT / 'source-catalog.json').write_text(json.dumps(source_catalog, indent=2) + '\n')
    library = Library(ROOT)
    selected = {row['id']: row for row in library.list_models()}
    cohort = library.availability_counts
    sources = {}
    source_by_id = {}
    for row in read(ROOT / 'source-catalog.json')['models']:
        omex = row.get('omex')
        if omex:
            sources[omex['archive']] = row
            source_by_id[omex['model_id']] = row
    summaries = read(ROOT / 'scripts/model_summaries.json')
    profiles = read(ROOT / 'qspquest_models/user_guides.json')
    listing = []
    for archive in sorted(ROOT.glob('models/*/*/model.omex')):
        folder = archive.parent
        preserved = curated_footer((folder / 'MODEL_CARD.md').read_text()) if (folder / 'MODEL_CARD.md').exists() else ''
        relative = archive.relative_to(ROOT).as_posix()
        with zipfile.ZipFile(archive) as z:
            index = json.loads(z.read('index.json'))
            native = index['native_execution']
            model = json.loads(z.read(native['model'])) if native.get('model') else {}
            requests = {sid: json.loads(z.read(path)) for sid, path in native['scenarios'].items()}
            scientific = {name: json.loads(z.read('scientific/' + name)) for name in ['model.json', 'equations.json', 'scenarios.json'] if 'scientific/' + name in z.namelist()}
            fitting = json.loads(z.read('fitting.json')) if 'fitting.json' in z.namelist() else {}
        ident, version = index['model_id'], index['model_version']
        source_only = source_only_candidate(read(folder / 'evidence.json'), index)
        row = selected[ident]
        availability = library.availability_records[ident + '/' + version]
        profile = {**profiles[ident + '/' + version], 'availability': availability.availability}
        assert profile['archive_sha256'] == read(folder / 'evidence.json')['omex_sha256'], 'stale guide archive pin'
        assert profile['starter'] in requests or not requests, (ident, version)
        source = sources.get(relative, {})
        if not source and scientific and ident in source_by_id:
            alternate = source_by_id[ident]
            if all(name in alternate.get('files', {}) for name in scientific):
                for name in scientific:
                    descriptor = alternate['files'][name]
                    if hashlib.sha256((ROOT / descriptor['path']).read_bytes()).hexdigest() != descriptor['sha256']:
                        raise ValueError('Selected source snapshot digest differs from the source catalog')
                if any(read(ROOT / alternate['files'][name]['path']) != value for name, value in scientific.items()):
                    # An earlier archive keeps the source snapshot it was built from.
                    snapshot = next((d for d in sorted((ROOT / 'sources' / alternate['id']).iterdir())
                                     if all((d / name).is_file() and read(d / name) == value
                                            for name, value in scientific.items())), None)
                    if snapshot is None:
                        raise ValueError('Alternate archive source context differs from its exact scientific documents')
                    alternate = {**alternate, 'version': snapshot.name, 'files': {
                        name: {'path': (snapshot / name).relative_to(ROOT).as_posix()} for name in scientific}}
                source = alternate
        source_model = read(ROOT / source['files']['model.json']['path']) if source else {}
        experiments = read(ROOT / source['files']['scenarios.json']['path']).get('scenarios', []) if source else []
        experiments = {s['id']: s for s in experiments}
        title = source_model.get('name') or row['name']
        description = source_model.get('description') or row.get('description') or model.get('description', '')
        reference = folder / 'SOURCE_REFERENCE.md'
        if not reference.exists():
            reference.write_text((folder / 'MODEL_CARD.md').read_text())
        reproduction = read(folder / 'SOURCE_REPRODUCTION.json')
        scenarios = list(requests)
        held = index.get('unavailable_scenario_ids', [])
        current = relative == row['archive']
        status = f'Runnable · {len(scenarios)} experiment' + ('s' if len(scenarios) != 1 else '') if scenarios else 'Inspection only · simulation unavailable'
        if profile['availability'] == 'source_replay':
            status = 'Source replay available; dynamic simulation unavailable'
        if not current and availability.availability != 'inspection_only':
            status = 'Retained alternate archive · source and stored-evidence inspection'
        if held and scenarios:
            status += f' · {len(held)} unavailable'
        lines = [f'# {title}', '', '[Browse models](../../../MODEL_CATALOG.md) · [Setup](../../../README.md#setup) · [Python](../../../tutorials/python-quickstart.md) · [R](../../../tutorials/r-quickstart.md)', '', summaries[ident], '', f'**{status}.** Version {version}.', '']
        if not current:
            lines += [f'This is an alternate version. [Open the default version](../{row["version"]}/MODEL_CARD.md) for the standard quickstart.', '']
        lines += ['## Availability and qualification', '',
                  f'Execution: `{availability.availability}`. Publication review: `{availability.publication_review}`.',
                  f'Units: `{availability.unit_status}`. Current-engine qualification: `{availability.current_engine_qualification}`.',
                  f'Supported operations: {", ".join(availability.supported_operations)}.',
                  f'Fitting supported: `{str(availability.fitting_supported).lower()}`; fit ready: `{str(availability.fit_ready).lower()}`.',
                  f'Evidence identity: `{availability.evidence_id}`.', '',
                  'A runnable preset describes available execution. Stored evidence does not establish qualification for a different engine build.', '',
                  '## What you can explore', '']
        if current and availability.fit_ready:
            location = lines.index('## What you can explore')
            lines[location:location] = [
                '## Archived synthetic fitting contract', '',
                f"This archive declares {len(fitting['workflows'])} synthetic parameter-recovery workflows. Archived fit readiness does not establish compatibility with the installed engine.", '',
                'Use the [fitting guide](../../../tutorials/library-fitting.md#prerequisites-and-discovery) to list compatible workflows and current engine holds before fitting. Preset simulation does not require fitting compatibility.', '',
                'These fixtures do not establish source-population reproduction, uncertainty or clinical use.', '',
            ]
        if current and row.get('source_family'):
            family = row['source_family']
            canonical = family['canonical_model']
            family_members = next(f['members'] for f in catalog['source_families'] if f['family_id'] == family['family_id'])
            related = ', '.join(f"[{m['model_id']}](../../../models/{m['model_id']}/{m['version']}/MODEL_CARD.md) (`{m['model_fidelity']}`, `{m['version']}`)" for m in family_members)
            location = lines.index('## What you can explore')
            lines[location:location] = ['## Related representations', '', f"Declared representation: `{row['model_fidelity']}`. Source family: `{family['family_id']}`; paper: `{family['paper_id']}`.",
                f"Canonical full representation: [{canonical['model_id']}](../../../models/{canonical['model_id']}/{canonical['version']}/MODEL_CARD.md), version `{canonical['version']}`.",
                f'Related representations: {related}.',
                'Related models represent the same paper; the link alone does not check their units or results.', '']
        questions = list(dict.fromkeys(q for sid in scenarios for q in experiments.get(sid, {}).get('scientific_questions', [])))
        if questions:
            lines += [f'- {q}' for q in questions[:6]] + ['']
        else:
            lines += [description, '']
        if reproduction.get('scenario_initialization'):
            contract = reproduction['scenario_initialization']
            lines += ['## Serotype initialization', '', contract['description'], '', contract['limitation'], '', contract['scope'], '']
        if reproduction.get('source_interpretations'):
            interpretation = reproduction['source_interpretations']
            lines += ['## Source equation interpretations', '', f"Archive SHA-256: `{interpretation['archive_sha256']}`. This lists selected choices only, not a full check against the paper.", '']
            for entry in interpretation['entries']:
                lines += [entry['source_locator'], '', entry['rationale'], '',
                          'Printed coordinates: ' + ', '.join(f'`{n}`' for n in entry['printed_coordinates']) + '.',
                          'Adopted coordinates: ' + ', '.join(f'`{n}`' for n in entry['adopted_coordinates']) + '.', '',
                          entry['conservation_implications'], '', entry['qualification_limits'], '']
        if reproduction.get("barrier_parameters"):
            barrier = reproduction["barrier_parameters"]
            lines += ["## Barrier inputs", "", barrier["description"], "", barrier["source_locator"], "", barrier["limits"], "", barrier["migration"], ""]
        if native.get('output_semantics'):
            semantics = native['output_semantics']
            lines += ['## Output identities', '', semantics['scope'], '',
                      semantics['unit_scope'], '', semantics['source_locator'], '',
                      '| Readout | Analyte identifier | Compartment identifier | Returned native unit | Archive source label |',
                      '| --- | --- | --- | --- | --- |']
            for identity in output_identity_rows(native, model):
                compartment = identity['compartment'] or 'undeclared'
                source_label = identity['source_label'] or 'undeclared'
                lines += [f"| `{cell(identity['readout'])}` | `{cell(identity['analyte'])}` | `{cell(compartment)}` | `{cell(identity['returned_unit'])}` | `{cell(source_label)}` |"]
            lines += ['', 'Inspect the same declarations using `model.output_semantics`. An undeclared identity is `None`; it is not inferred from the readout name.', '']
        if scenarios:
            first = profile['starter']
            lines += ['## Run an experiment' if current else '## Inspect a retained archive', '', experiments.get(first, {}).get('description', '') if current else 'This version is retained for source and stored-evidence inspection. Use the linked current version for the supported simulation quickstart.', '', 'Complete [setup](../../../README.md#setup), then run this Python code from any working directory:', '', '```python']
            if current:
                lines += ['from qspquest_models import Library', '', f"model = Library().load('{ident}', version='{version}')"]
            else:
                digest = read(folder / 'evidence.json')['omex_sha256']
                lines += ['from qspquest_models import Library, load_archive', '', 'model = load_archive(', f"    Library().root / '{relative}',", f"    expected_sha256='{digest}',", ')']
            lines += ([f"result = model.run('{first}')", "model.write_csv(result, 'model-example-python.csv')", "print(len(result['times']), 'rows')"] if current else ["print(model.model_id, model.index['model_version'])", "print(model.scenario_ids)"]) + ['```', '', '### Choose an experiment' if current else '### Archived experiments', '', 'A preset is a named experiment with fixed inputs. Summary and table replays return stored', 'values; they are not new fits and may not change over time.', '', '| Experiment ID (pass to `model.run`) | Purpose | Time range | Rows |' if current else '| Archived experiment ID | Purpose | Time range | Rows |', '| --- | --- | --- | ---: |']
            if len(scenarios) > 12:
                lines[-2:-2] = ['<details>', f'<summary>Browse all {len(scenarios)} runnable experiments</summary>', '']
            for sid, req in requests.items():
                exp = experiments.get(sid, {})
                label = exp.get('description') or exp.get('name') or sid.replace('_', ' ').replace('-', ' ').capitalize()
                regimen = req['regimen']
                start, end = regimen['start'], regimen['end']
                lines += [f"| `{sid}` | {cell(label)} | {start['value']:g}–{end['value']:g} {end['unit']} | {len(regimen['observations'])} |"]
            if len(scenarios) > 12:
                lines += ['', '</details>']
            req = requests[first]
            lines += ['', '## Inputs and outputs', '', 'Each experiment supplies the parameters, initial state, dosing schedule and sampling times.', '[Compare presets or change an input](../../../tutorials/change-inputs.md) when exploring another condition.', '', '`model-example-python.csv` contains `time`, `side` and the primary readouts below. `side` distinguishes' if current else 'The archived primary table contains `time`, `side` and the readouts below. `side` distinguishes', 'samples before (`pre`) and after (`post`) a dosing or other discrete event.', 'State columns use `state__`; retained constant source values use `source__`.', '', '| Primary column | Meaning | Unit |', '| --- | --- | --- |']
            source_parameters = source_model.get('parameters', {})
            for output in profile['readouts']:
                kind, name = output['kind'], output['name']
                prefix = {'output': '', 'state': 'state__', 'source_parameter': 'source__'}[kind]
                unit = source_parameters[name]['unit'] if kind == 'source_parameter' else native[{'output': 'outputs', 'state': 'states'}[kind]][name]['unit']
                lines += [f"| `{prefix}{name}` | {cell(output['meaning'])} | `{unit}` |"]
            if profile['availability'] == 'source_replay':
                lines += ['', '**This starter is a source replay.** Its values are stored constants or short checks from the source.', 'This version cannot simulate over time. Zero drug states do not show a treatment response.']
            if current:
                lines += ['', 'Python exports these primary readouts by default. To export every output and biological state:', '', '```python', "model.write_csv(result, 'technical-trajectory.csv', all_readouts=True)", '```', '', *cli_example(current, ident, version, first), 'In R, `qspquest_data_frame(result)` returns the same primary columns.', 'Use `qspquest_data_frame(result, all_readouts = TRUE)` for the complete table.', '[R setup and examples](../../../tutorials/r-quickstart.md).', '']
            else:
                lines += ['', 'The table describes archived primary readouts. Use the current-version guide for supported simulation and CSV or R data-frame export.', '']
            lines += ['<details>', f"<summary>Technical inventory: {len(native['outputs'])} outputs and {len(native['states'])} states</summary>", '', '| Technical column | Unit |', '| --- | --- |']
            for kind, prefix in [('outputs', ''), ('states', 'state__')]:
                lines += [f"| `{prefix}{name}` | `{out['unit']}` |" for name, out in native[kind].items()]
            lines += ['', '</details>', '', 'Column names follow the source paper. A unit of `1` means the engine uses the source\'s number', 'as-is, without a physical unit or conversion; do not infer a unit from the column name.', '[How to interpret outputs](../../../tutorials/understand-results.md) explains this distinction.', '']
            preview_path = folder / 'starter-preview.json'
            if source_only:
                if preview_path.exists():
                    raise ValueError('Source-only candidate cannot reuse a numerical starter preview')
                lines += ['### Result qualification', '',
                          'No numerical reference is recorded for this archive version. The complete JSON retains its archive digest, model/request identity, time/side grid, output units and qualification scope.',
                          'Inspect those fields before interpreting a result; reproducible execution availability does not establish physical, biological, fitting or clinical qualification.', '']
            elif preview_path.exists():
                preview = read(preview_path)
                assert preview['scenario_id'] == first and preview['archive_sha256'] == read(folder / 'evidence.json')['omex_sha256']
                expected_names = [({'output': '', 'state': 'state__', 'source_parameter': 'source__'}[r['kind']] + r['name']) for r in profile['readouts']]
                assert [c['name'] for c in preview['columns']] == expected_names
                lines += ['### Check your result' if current else '### Stored reference result', '', f"The `{first}` starter has **{preview['rows']} rows**. Reference checkpoints:", '', '| Column | First row | Minimum (time, side) | Maximum (time, side) | Last row |', '| --- | ---: | --- | --- | ---: |']
                for column in preview['columns']:
                    low = f"{column['minimum']:.6g} ({column['minimum_time']:g} {preview['time_unit']}, {column['minimum_side']})"
                    high = f"{column['maximum']:.6g} ({column['maximum_time']:g} {preview['time_unit']}, {column['maximum_side']})"
                    lines += [f"| `{column['name']}` | {column['first']:.6g} | {low} | {high} | {column['last']:.6g} |"]
                lines += ['', 'These rounded values help you recognize the expected result; they are not pass/fail tolerances.', 'The [full starter reference](starter-preview.json) contains ' + ('simulated' if profile['availability'] == 'dynamic' else 'published') + ' values produced by running this archive.', 'The original stored CSV may omit states.', '[Read the original stored result without installing the engine](../../../tutorials/understand-results.md#read-a-stored-result).', '']
            else:
                raise ValueError(f'Missing starter preview for {ident}; run scripts/validate_starters.py --write-previews')
        else:
            lines += ['This version cannot run simulations.', 'You can inspect its source files, but a simulation command will fail.', '', '[Choose a runnable model](../../../MODEL_CATALOG.md) or inspect the', '[unavailable experiment details](INTERCHANGE_AND_EXECUTION_HOLDS.json).', '']
        unit_limit = ('Only the PK dose and concentrations above declare physical units; no units have been independently checked.' if native.get('dose_contracts') else 'Units have not been independently checked for this version.')
        lines += ['## Interpretation and limits', '', 'These examples use fixed inputs. They do not perform population fitting or support clinical dosing decisions.', unit_limit, '']
        guards = list(dict.fromkeys(g for sid in scenarios for g in experiments.get(sid, {}).get('interpretation_guardrails', [])))
        lines += [f'- {g}' for g in guards[:6]]
        if len(guards) > 6:
            lines += ['', '<details>', '<summary>Additional experiment-specific interpretation notes</summary>', ''] + [f'- {g}' for g in guards[6:]] + ['', '</details>']
        for key in ['unit_scope', 'reproduced']:
            if reproduction.get(key):
                lines += ['', str(reproduction[key])]
        omitted = reproduction.get('not_reproduced', [])
        if omitted:
            lines += ['', 'Outside this version’s scope:', ''] + [f'- {x}' for x in omitted]
        if held:
            lines += ['', f'**{len(held)} experiments cannot be simulated.** See [why they are unavailable](INTERCHANGE_AND_EXECUTION_HOLDS.json).']
        footer = SOURCE_FOOTER.replace('Stored result evidence', 'Archive qualification record') if source_only else SOURCE_FOOTER
        lines += ['', '## Reference', '', footer, '']
        if preserved:
            lines += [preserved, '']
        (folder / 'MODEL_CARD.md').write_text(minimal_card(re.sub(r'\n{3,}', '\n\n', '\n'.join(reader_order(lines)))))
        if current:
            listing.append((topic(ident), title, folder.relative_to(ROOT).as_posix(), summaries[ident], status))
    lines = ['# Choose a model', '', '[Start here](README.md) · [Python](tutorials/python-quickstart.md) · [R](tutorials/r-quickstart.md) · [Understand results](tutorials/understand-results.md)', '', f"Browse {cohort['selected_model_identities']} models below, grouped by topic. Use your browser’s Find command to search for a drug,", 'disease or mechanism. Each model guide lists its experiments and outputs.', availability_sentence(cohort), '', '## Suggested starting points', '', '| Question | Model or tutorial |', '| --- | --- |', f'| How do I run and plot a published PK/PD model? | [Rituximab and B-cell dynamics](models/qspquest_serkland_2025_rituximab_ms_pkpd/{selected["qspquest_serkland_2025_rituximab_ms_pkpd"]["version"]}/MODEL_CARD.md) |', '| How does local gating affect tumor versus systemic occupancy? | [Target-gated cargo walkthrough](tutorials/qsp-gated-cargo.md) |', f'| How does exposure change biomarker turnover? | [Small turnover benchmark](models/qspquest_diffdose_2026_idr_benchmark/{selected["qspquest_diffdose_2026_idr_benchmark"]["version"]}/MODEL_CARD.md) |', '', 'Pharmacokinetic (PK) models describe drug exposure, pharmacodynamic (PD) models describe drug effects,', 'physiologically based pharmacokinetic (PBPK) models describe distribution through physiological compartments,', 'and quantitative systems pharmacology (QSP) models describe interacting biological mechanisms.', 'PopPK (population pharmacokinetics) in a model name describes its source; these library examples run fixed parameters, not population fits.', '', '## Browse by topic', '']
    categories = sorted({entry[0] for entry in listing})
    for category in categories:
        anchor = re.sub(r'[^\w\s-]', '', category.lower()).replace(' ', '-')
        lines += [f'- [{category}](#{anchor})']
    for category in categories:
        lines += ['', f'## {category}', '', '| Model | What it describes | Availability |', '| --- | --- | --- |']
        for _, title, path, description, status in sorted(x for x in listing if x[0] == category):
            lines += [f'| [{cell(title)}]({path}/MODEL_CARD.md) | {cell(description)} | {status} |']
    lines += ['', '## Search from the terminal', '', '```sh', 'python -m qspquest_models --search rituximab --runnable', '```', '', 'Add `--format json` for machine-readable output. The [technical reference](tutorials/model-format.md)', 'covers version selection and archive details.', '']
    (ROOT / 'MODEL_CATALOG.md').write_text('\n'.join(lines))
    readme = ROOT / 'README.md'
    text = readme.read_text()
    start = text.index('The library contains ')
    end = text.index('\n\n## Setup', start)
    summary = (library_sentence(cohort) + ' '
               f"Together they provide {cohort['selected_preset_requests']} preset experiments.\n"
               "Examples use fixed parameters, their units have not been independently checked,\n"
               "and they are not intended for clinical dose selection.")
    readme.write_text(text[:start] + summary + text[end:])
    print(f'Wrote {len(listing)} catalog entries and {len(library.availability_records)} model guides.')


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__,
                            formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    build()
