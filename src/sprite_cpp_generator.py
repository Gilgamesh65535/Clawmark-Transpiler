import jinja2
import json
import math
import re

from cpp_util import cpp_str
import expression_generator
import statement_generator

# Load the Jinja2 template
template_loader = jinja2.FileSystemLoader(searchpath="./templates")
template_env = jinja2.Environment(loader=template_loader)

hat_blocks = [
    'event_whenflagclicked',
    'event_whenkeypressed',
    'event_whenthisspriteclicked',
    'event_whentouchingobject',
    'event_whenstageclicked',
    'event_whenbackdropswitchesto',
    'event_whengreaterthan',
    'event_whenbroadcastreceived',
    'control_start_as_clone'
]

hat_type_map = {
    'event_whenflagclicked': 'HatType::WHEN_FLAG_CLICKED',
    'event_whenkeypressed': 'HatType::WHEN_KEY_PRESSED',
    'event_whenthisspriteclicked': 'HatType::WHEN_THIS_SPRITE_CLICKED',
    'event_whentouchingobject': 'HatType::WHEN_TOUCHING_OBJECT',
    'event_whenstageclicked': 'HatType::WHEN_STAGE_CLICKED',
    'event_whenbackdropswitchesto': 'HatType::WHEN_BACKDROP_SWITCHES_TO',
    'event_whengreaterthan': 'HatType::WHEN_GREATER_THAN',
    'event_whenbroadcastreceived': 'HatType::WHEN_BROADCAST_RECEIVED',
    'control_start_as_clone': 'HatType::WHEN_START_AS_CLONE'
}

def hat_type_to_cpp(opcode):
    return hat_type_map.get(opcode, 'HatType::WHEN_FLAG_CLICKED')

template_env.filters['hat_type_to_cpp'] = hat_type_to_cpp

def cpp_double(v):
    '''Prints a float as valid C++, including infinity and NaN.'''
    if math.isnan(v):
        return 'std::numeric_limits<double>::quiet_NaN()'
    if math.isinf(v):
        inf = 'std::numeric_limits<double>::infinity()'
        return inf if v > 0 else f'(-{inf})'
    return repr(v)

def value_to_cpp(value):
    if isinstance(value, bool):
        return 'true' if value else 'false'
    elif isinstance(value, (int, float)):
        return cpp_double(float(value))
    elif isinstance(value, str):
        return f'std::string({cpp_str(value)})'
    raise TypeError(f'value_to_cpp: unsupported value {value!r} ({type(value).__name__})')

def proccode_to_fn_name(proccode, sprite_index, proc_index):
    '''Turns a proccode into a unique, valid C++ function name.'''
    name = re.sub(r'%[bsn]', '', proccode)
    name = re.sub(r'[^a-zA-Z0-9]', '_', name)
    name = re.sub(r'_+', '_', name).strip('_')
    base = f'sprite{sprite_index}_proc{proc_index}'
    return f'{base}_{name}' if name else base

def iter_blocks(blocks):
    '''Yields (id, block) for real blocks only.
    Scratch stores loose variable/list reporters as lists, not dicts. Skip them.'''
    for block_id, block in blocks.items():
        if isinstance(block, dict):
            yield block_id, block

def resolve_input(input_value, blocks):
    inner = input_value[1]

    if isinstance(inner, list):
        if len(inner) >= 3:
            primitive_type = inner[0]
            name = inner[1]
            identifier = inner[2]
            if primitive_type == 12:
                return {
                    'opcode': 'data_variable',
                    'fields': {'VARIABLE': [name, identifier]}
                }
            elif primitive_type == 13:
                return {
                    'opcode': 'data_listcontents',
                    'fields': {'LIST': [name, identifier]}
                }

        raw = inner[1]
        try:
            return { 'type': 'literal', 'value': float(raw) }
        except (ValueError, TypeError):
            return { 'type': 'literal', 'value': str(raw) }
    elif isinstance(inner, str):
        referenced = blocks[inner]
        if referenced['shadow'] and 'fields' in referenced and referenced['fields']:
            field_key = list(referenced['fields'].keys())[0]
            return { 'type': 'literal', 'value': referenced['fields'][field_key][0] }
        else:
            return resolve_block(inner, blocks)

    return { 'type': 'literal', 'value': 0.0 }

def resolve_block(block_id, blocks):
    block = blocks[block_id]
    result = { 'opcode': block['opcode'], 'inputs': {} }

    if block['inputs']:
        result['inputs'] = {}
        for input_name, input_value in block['inputs'].items():
            if input_name == 'SUBSTACK' or input_name == 'SUBSTACK2':
                result['inputs'][input_name] = resolve_sequence(input_value[1], blocks)
            else:
                result['inputs'][input_name] = resolve_input(input_value, blocks)

    if block['fields']:
        result['fields'] = block['fields']
    if block.get('mutation'):
        mutation = dict(block['mutation'])
        if 'argumentids' in mutation:
            mutation['argumentids'] = json.loads(mutation['argumentids'])
        if 'argumentnames' in mutation:
            mutation['argumentnames'] = json.loads(mutation['argumentnames'])
        result['mutation'] = mutation

    return result

def resolve_sequence(first_block_id, blocks):
    sequence = []
    current_id = first_block_id
    while current_id is not None:
        sequence.append(resolve_block(current_id, blocks))
        current_id = blocks[current_id]['next']
    return sequence

def generate_script_body(thread, all_blocks, procedures):
    state_counter = [0]
    blocks = thread
    lines = [
        '    extern double g_timer;',
        '    double& timer = g_timer;',
        '    for (;;) {',
        '    switch (thread.state) {',
        '    case 0:',
    ]
    lines += statement_generator.generate_cpp_statements(blocks, all_blocks, state_counter, procedures)
    lines += [
        '        return ThreadStatus::DONE;',
        '    }',
        '    return ThreadStatus::DONE;',
        '    }',
    ]
    return '\n'.join(lines)

def generate_procedure_function(proc, all_blocks, procedures):
    expression_generator.current_params = proc['param_names']
    try:
        body = generate_script_body(proc['body'], all_blocks, procedures)
    finally:
        expression_generator.current_params = []
    return (f'static ThreadStatus {proc["fn_name"]}(Thread& thread) {{\n'
            f'    RenderedTarget& target = *thread.target;\n{body}\n}}\n')

def generate_threads(blocks):
    threads = []

    for block_id, block in iter_blocks(blocks):
        if block['opcode'] in hat_blocks and block['next'] is not None:
            match_fields = {}

            for field_name, field_value in block.get('fields', {}).items():
                if isinstance(field_value, list) and field_value:
                    match_fields[field_name] = field_value[0]

            threads.append({
                'opcode': block['opcode'],
                'matchFields': match_fields,
                'blocks': resolve_sequence(block['next'], blocks)
            })

    return threads

def generate_sprite_cpp(target, index):
    if target['isStage']:
        target['x'] = 0.0
        target['y'] = 0.0
        target['size'] = 100.0
        target['direction'] = 90.0
        target['visible'] = True
        target['draggable'] = False
        target['rotationStyle'] = 'all around'
    for costume in target['costumes']:
        if isinstance(costume['rotationCenterX'], int):
            costume['rotationCenterX'] = float(costume['rotationCenterX'])
        if isinstance(costume['rotationCenterY'], int):
            costume['rotationCenterY'] = float(costume['rotationCenterY'])

    blocks = target['blocks']

    # Build the procedure lookup: proccode -> everything the call sites and body generator need
    procedures = {}
    for block_id, block in iter_blocks(blocks):
        if block['opcode'] != 'procedures_definition':
            continue  # Skip non-procedure-definition blocks
        prototype = blocks[block['inputs']['custom_block'][1]]
        mutation = prototype['mutation']
        proccode = mutation['proccode']
        procedures[proccode] = {
            'fn_name': proccode_to_fn_name(proccode, index, len(procedures)),
            'param_names': json.loads(mutation.get('argumentnames', '[]')),
            'arg_ids': json.loads(mutation.get('argumentids', '[]')),
            'kinds': re.findall(r'%[bsn]', proccode),  # one per parameter, in order
            'warp': str(mutation.get('warp', 'false')).lower() == 'true',  # not used yet
            'body': resolve_sequence(block['next'], blocks) if block['next'] else [],
        }

    # Forward declarations let procedures call each other and themselves in any order
    procedure_declarations = [
        f'static ThreadStatus {p["fn_name"]}(Thread& thread);' for p in procedures.values()
    ]
    procedure_functions = [
        generate_procedure_function(p, blocks, procedures) for p in procedures.values()
    ]

    threads = generate_threads(blocks)
    script_bodies = [
        generate_script_body(thread['blocks'], blocks, procedures) for thread in threads
    ]

    template = template_env.get_template('sprite.cpp.jinja')
    return template.render(
        target=target,
        sprite_index=index,
        value_to_cpp=value_to_cpp,
        threads=threads,
        script_bodies=script_bodies,
        procedure_declarations=procedure_declarations,
        procedure_functions=procedure_functions
    )

def generate_register_cpp(targets):
    template = template_env.get_template('register.cpp.jinja')
    return template.render(targets=targets)

def match_fields_to_cpp(match_fields):
    entries = [f'{{{cpp_str(k)}, {cpp_str(v)}}}' for k, v in match_fields.items()]
    if not entries:
        return '{}'
    return 'std::unordered_map<std::string, std::string>{' + ', '.join(entries) + '}'

template_env.filters['match_fields_to_cpp'] = match_fields_to_cpp
template_env.filters['cpp_str'] = cpp_str