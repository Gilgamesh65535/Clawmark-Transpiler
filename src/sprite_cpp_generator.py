import jinja2
from numpy import double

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

# Register Python helpers used by Jinja filters in templates
template_env.filters['hat_type_to_cpp'] = hat_type_to_cpp

def value_to_cpp(value):
    if isinstance(value, bool):
        return str(value).lower()
    elif isinstance(value, (int, float)):
        return f"{float(value)}"
    elif isinstance(value, str):
        return f'"{value}"'

def resolve_input(input_value, blocks):
    inner = input_value[1]

    if isinstance(inner, list):
        # Scratch variable/list primitives are [12/13, name, id]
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
        # It's a block ID, check if it's a shadow block (dropdown)
        referenced = blocks[inner]
        if referenced['shadow'] and 'fields' in referenced and referenced['fields']:
            # It's a dropdown like costume name
            field_key = list(referenced['fields'].keys())[0]
            return { 'type': 'literal', 'value': referenced['fields'][field_key][0] }
        else:
            return resolve_block(inner, blocks)
    
    return { 'type': 'literal', 'value': 0.0 }

def resolve_block(block_id, blocks):
    block = blocks[block_id]
    result = { 'opcode': block['opcode'], 'inputs': {} }
    
    # Resolve inputs
    if block['inputs']:
        result['inputs'] = {}
        for input_name, input_value in block['inputs'].items():
            if input_name == 'SUBSTACK' or input_name == 'SUBSTACK2':
                # Substack is a sequence of blocks, not a single reporter
                result['inputs'][input_name] = resolve_sequence(input_value[1], blocks)
            else:
                result['inputs'][input_name] = resolve_input(input_value, blocks)
    
    # Carry over fields (like costume names, operators etc)
    if block['fields']:
        result['fields'] = block['fields']
    
    return result

def resolve_sequence(first_block_id, blocks):
    sequence = []
    current_id = first_block_id
    while current_id is not None:
        sequence.append(resolve_block(current_id, blocks))
        current_id = blocks[current_id]['next']
    return sequence

def generate_cpp_expression(block):
    '''Converts a reporter block or literal into a C++ expression string.'''

    if block.get('type') == 'literal':
        v = block['value']
        if isinstance(v, float):
            return f"{v}"
        elif isinstance(v, bool):
            return 'true' if v else 'false'
        else:
            return f'std::string("{v}")'

    opcode = block['opcode']

    # Motion
    if opcode == 'motion_xposition':
        return 'Motion::getX(target)'
    elif opcode == 'motion_yposition':
        return 'Motion::getY(target)'
    elif opcode == 'motion_direction':
        return 'Motion::getDirection(target)'
    # Looks
    elif opcode == 'looks_size':
        return 'Looks::getSize(target)'
    elif opcode == 'looks_costumenumbername':
        number_or_name = (
            generate_cpp_expression(block['inputs']['NUMBER_NAME'])
            if 'NUMBER_NAME' in block.get('inputs', {})
            else f'"{block["fields"]["NUMBER_NAME"][0]}"'
        )
        return f'Looks::getCostumeNumberName(target, {number_or_name})'
    elif opcode == 'looks_backdropnumbername':
        number_or_name = (
            generate_cpp_expression(block['inputs']['NUMBER_NAME'])
            if 'NUMBER_NAME' in block.get('inputs', {})
            else f'"{block["fields"]["NUMBER_NAME"][0]}"'
        )
        return f'Looks::getBackdropNumberName({number_or_name})'
    elif opcode == 'sensing_touchingobject':
        object_name = generate_cpp_expression(block['inputs']['TOUCHINGOBJECTMENU'])
        return f'Sensing::touchingObject(target, {object_name})'
    elif opcode == 'sensing_touchingcolor':
        color = generate_cpp_expression(block['inputs']['COLOR'])
        return f'Sensing::touchingColor(target, {color})'
    elif opcode == 'sensing_coloristouchingcolor':
        color1 = generate_cpp_expression(block['inputs']['COLOR'])
        color2 = generate_cpp_expression(block['inputs']['COLOR2'])
        return f'Sensing::colorTouchingColor(target, {color1}, {color2})'
    elif opcode == 'sensing_distanceto':
        object_name = generate_cpp_expression(block['inputs']['DISTANCETOMENU'])
        return f'Sensing::distanceTo(target, {object_name})'
    elif opcode == 'sensing_timer':
        return 'Sensing::getTimer()'
    elif opcode == 'sensing_of':
        property = block['fields']['PROPERTY'][0]
        object_name = generate_cpp_expression(block['inputs']['OBJECT'])
        return f'Sensing::getAttributeOf("{property}", {object_name})'
    elif opcode == 'sensing_mousex':
        return 'Sensing::getMouseX()'
    elif opcode == 'sensing_mousey':
        return 'Sensing::getMouseY()'
    elif opcode == 'sensing_mousedown':
        return 'Sensing::getMouseDown()'
    elif opcode == 'sensing_keypressed':
        key = generate_cpp_expression(block['inputs']['KEY_OPTION'])
        return f'Sensing::getKeyPressed({key})'
    elif opcode == 'sensing_current':
        current_menu = block['fields']['PROPERTY'][0]
        return f'Sensing::current("{current_menu}")'
    elif opcode == 'sensing_dayssince2000':  # WE <3 THE DAYS SINCE 2000 BLOCK!!!
        return 'Sensing::daysSince2000()'
    elif opcode == 'sensing_loudness':
        return 'Sensing::getLoudness()'
    elif opcode == 'sensing_loud':
        return 'Sensing::isLoud()'
    elif opcode == 'sensing_answer':
        return 'Sensing::getAnswer()'
    elif opcode == 'sensing_username':
        return 'Sensing::getUsername()'
    # Operators
    elif opcode == 'operator_add':
        a = generate_cpp_expression(block['inputs']['NUM1'])
        b = generate_cpp_expression(block['inputs']['NUM2'])
        return f'Operators::add({a}, {b})'
    elif opcode == 'operator_subtract':
        a = generate_cpp_expression(block['inputs']['NUM1'])
        b = generate_cpp_expression(block['inputs']['NUM2'])
        return f'Operators::subtract({a}, {b})'
    elif opcode == 'operator_multiply':
        a = generate_cpp_expression(block['inputs']['NUM1'])
        b = generate_cpp_expression(block['inputs']['NUM2'])
        return f'Operators::multiply({a}, {b})'
    elif opcode == 'operator_divide':
        a = generate_cpp_expression(block['inputs']['NUM1'])
        b = generate_cpp_expression(block['inputs']['NUM2'])
        return f'Operators::divide({a}, {b})'
    elif opcode == 'operator_lt':
        a = generate_cpp_expression(block['inputs']['OPERAND1'])
        b = generate_cpp_expression(block['inputs']['OPERAND2'])
        return f'Operators::lt({a}, {b})'
    elif opcode == 'operator_equals':
        a = generate_cpp_expression(block['inputs']['OPERAND1'])
        b = generate_cpp_expression(block['inputs']['OPERAND2'])
        return f'Operators::equals({a}, {b})'
    elif opcode == 'operator_gt':
        a = generate_cpp_expression(block['inputs']['OPERAND1'])
        b = generate_cpp_expression(block['inputs']['OPERAND2'])
        return f'Operators::gt({a}, {b})'
    elif opcode == 'operator_and':
        a = generate_cpp_expression(block['inputs']['OPERAND1'])
        b = generate_cpp_expression(block['inputs']['OPERAND2'])
        return f'Operators::and_({a}, {b})'
    elif opcode == 'operator_or':
        a = generate_cpp_expression(block['inputs']['OPERAND1'])
        b = generate_cpp_expression(block['inputs']['OPERAND2'])
        return f'Operators::or_({a}, {b})'
    elif opcode == 'operator_not':
        operand = generate_cpp_expression(block['inputs']['OPERAND'])
        return f'Operators::not_({operand})'
    elif opcode == 'operator_random':
        from_ = generate_cpp_expression(block['inputs']['FROM'])
        to = generate_cpp_expression(block['inputs']['TO'])
        return f'Operators::random({from_}, {to})'
    elif opcode == 'operator_join':
        string1 = generate_cpp_expression(block['inputs']['STRING1'])
        string2 = generate_cpp_expression(block['inputs']['STRING2'])
        return f'Operators::join({string1}, {string2})'
    elif opcode == 'operator_letter_of':
        letter = generate_cpp_expression(block['inputs']['LETTER'])
        string = generate_cpp_expression(block['inputs']['STRING'])
        return f'Operators::letterOf({letter}, {string})'
    elif opcode == 'operator_length':
        string = generate_cpp_expression(block['inputs']['STRING'])
        return f'Operators::length({string})'
    elif opcode == 'operator_contains':
        string1 = generate_cpp_expression(block['inputs']['STRING1'])
        string2 = generate_cpp_expression(block['inputs']['STRING2'])
        return f'Operators::contains({string1}, {string2})'
    elif opcode == 'operator_mod':
        a = generate_cpp_expression(block['inputs']['NUM1'])
        b = generate_cpp_expression(block['inputs']['NUM2'])
        return f'Operators::mod({a}, {b})'
    elif opcode == 'operator_round':
        num = generate_cpp_expression(block['inputs']['NUM'])
        return f'Operators::round({num})'
    elif opcode == 'operator_mathop':
        operator = block['fields']['OPERATOR'][0]
        operand = generate_cpp_expression(block['inputs']['NUM'])
        return f'Operators::mathOp("{operator}", {operand})'
    # Data
    elif opcode == 'data_variable':
        var_name = block['fields']['VARIABLE'][0]
        return f'Data::getVariable(target, "{var_name}")'
    elif opcode == 'data_listcontents':
        list_name = block['fields']['LIST'][0]
        return f'Data::getListContents(target, "{list_name}")'
    elif opcode == 'data_itemoflist':
        index = generate_cpp_expression(block['inputs']['INDEX'])
        list_name = block['fields']['LIST'][0]
        return f'Data::getItemOfList(target, "{list_name}", {index})'
    elif opcode == 'data_itemnumoflist':
        list_name = block['fields']['LIST'][0]
        return f'Data::getItemNumOfList(target, "{list_name}")'
    elif opcode == 'data_lengthoflist':
        list_name = block['fields']['LIST'][0]
        return f'Data::lengthOfList(target, "{list_name}")'
    elif opcode == 'data_listcontainsitem':
        list_name = block['fields']['LIST'][0]
        item = generate_cpp_expression(block['inputs']['ITEM'])
        return f'Data::listContainsItem(target, "{list_name}", {item})'
    else:
        return f'0.0  // TODO: expression {opcode}'

def generate_cpp_statements(blocks, state_counter):
    '''
    Recursively converts a list of stack blocks into C++ code lines.
    state_counter is a list with one int inside so we can mutate it in recursion.
    Returns a list of strings (lines of C++ code).
    '''

    lines = []

    for block in blocks:
        opcode = block.get('opcode')

        # Motion
        if opcode == 'motion_movesteps':
            steps = generate_cpp_expression(block['inputs']['STEPS'])
            lines.append(f'        Motion::moveSteps(target, {steps});')
        elif opcode == 'motion_gotoxy':
            x = generate_cpp_expression(block['inputs']['X'])
            y = generate_cpp_expression(block['inputs']['Y'])
            lines.append(f'        Motion::goToXY(target, {x}, {y});')
        elif opcode == 'motion_goto':
            destination = generate_cpp_expression(block['inputs']['TO'])
            lines.append(f'        Motion::goTo(target, {destination});')
        elif opcode == 'motion_turnright':
            degrees = generate_cpp_expression(block['inputs']['DEGREES'])
            lines.append(f'        Motion::turnRight(target, {degrees});')
        elif opcode == 'motion_turnleft':
            degrees = generate_cpp_expression(block['inputs']['DEGREES'])
            lines.append(f'        Motion::turnLeft(target, {degrees});')
        elif opcode == 'motion_pointindirection':
            direction = generate_cpp_expression(block['inputs']['DIRECTION'])
            lines.append(f'        Motion::pointInDirection(target, {direction});')
        elif opcode == 'motion_pointtowards':
            target = generate_cpp_expression(block['inputs']['TOWARDS'])
            lines.append(f'        Motion::pointTowards(target, {target});')
        elif opcode == 'motion_glidesecstoxy':
            secs = generate_cpp_expression(block['inputs']['SECS'])
            x = generate_cpp_expression(block['inputs']['X'])
            y = generate_cpp_expression(block['inputs']['Y'])
            lines.append(f'        Motion::glide(target, {secs}, {x}, {y});')
        elif opcode == 'motion_glideto':
            secs = generate_cpp_expression(block['inputs']['SECS'])
            target = generate_cpp_expression(block['inputs']['TO'])
            lines.append(f'        Motion::glideTo(target, {secs}, {target});')
        elif opcode == 'motion_ifonedgebounce':
            lines.append(f'        Motion::ifOnEdgeBounce(target);')
        elif opcode == 'motion_setrotationstyle':
            fields = block.get('fields', {})
            inputs = block.get('inputs', {})

            if 'ROTATION_STYLE' in fields:
                style = fields['ROTATION_STYLE'][0]
            elif 'ROTATION_STYLE' in inputs:
                style_value = generate_cpp_expression(inputs['ROTATION_STYLE'])
                lines.append(f'        Motion::setRotationStyle(target, {style_value});')
                continue
            else:
                style = 'all around'

            style_enum = {
                'all around': 'RotationStyle::ALL_AROUND',
                'left-right': 'RotationStyle::LEFT_RIGHT',
                'don\'t rotate': 'RotationStyle::DONT_ROTATE',
            }.get(style.lower(), 'RotationStyle::ALL_AROUND')
            lines.append(f'        Motion::setRotationStyle(target, {style_enum});')
        elif opcode == 'motion_changexby':
            dx = generate_cpp_expression(block['inputs']['DX'])
            lines.append(f'        Motion::changeX(target, {dx});')
        elif opcode == 'motion_setx':
            x = generate_cpp_expression(block['inputs']['X'])
            lines.append(f'        Motion::setX(target, {x});')
        elif opcode == 'motion_changeyby':
            dy = generate_cpp_expression(block['inputs']['DY'])
            lines.append(f'        Motion::changeY(target, {dy});')
        elif opcode == 'motion_sety':
            y = generate_cpp_expression(block['inputs']['Y'])
            lines.append(f'        Motion::setY(target, {y});')
        # Looks
        elif opcode == 'looks_say':
            message = generate_cpp_expression(block['inputs']['MESSAGE'])
            lines.append(f'        Looks::say(target, {message});')
        elif opcode == 'looks_sayforsecs':
            message = generate_cpp_expression(block['inputs']['MESSAGE'])
            secs = generate_cpp_expression(block['inputs']['SECS'])
            lines.append(f'        Looks::sayForSecs(target, {message}, {secs});')
        elif opcode == 'looks_think':
            message = generate_cpp_expression(block['inputs']['MESSAGE'])
            lines.append(f'        Looks::think(target, {message});')
        elif opcode == 'looks_thinkforsecs':
            message = generate_cpp_expression(block['inputs']['MESSAGE'])
            secs = generate_cpp_expression(block['inputs']['SECS'])
            lines.append(f'        Looks::thinkForSecs(target, {message}, {secs});')
        elif opcode == 'looks_show':
            lines.append(f'        Looks::show(target);')
        elif opcode == 'looks_hide':
            lines.append(f'        Looks::hide(target);')
        elif opcode == 'looks_switchcostumeto':
            costume = generate_cpp_expression(block['inputs']['COSTUME'])
            lines.append(f'        Looks::switchCostume(target, {costume});')
        elif opcode == 'looks_switchbackdropto':
            backdrop = generate_cpp_expression(block['inputs']['BACKDROP'])
            lines.append(f'        Looks::switchBackdrop({backdrop});')
        elif opcode == 'looks_nextcostume':
            lines.append(f'        Looks::nextCostume(target);')
        elif opcode == 'looks_nextbackdrop':
            lines.append(f'        Looks::nextBackdrop();')
        elif opcode == 'looks_changeeffectby':
            effect = block['fields']['EFFECT'][0]
            change = generate_cpp_expression(block['inputs']['CHANGE'])
            lines.append(f'        Looks::changeEffect(target, "{effect}", {change});')
        elif opcode == 'looks_seteffectto':
            effect = block['fields']['EFFECT'][0]
            value = generate_cpp_expression(block['inputs']['VALUE'])
            lines.append(f'        Looks::setEffect(target, "{effect}", {value});')
        elif opcode == 'looks_cleargraphiceffects':
            lines.append(f'        Looks::clearEffects(target);')
        elif opcode == 'looks_changesizeby':
            change = generate_cpp_expression(block['inputs']['CHANGE'])
            lines.append(f'        Looks::changeSize(target, {change});')
        elif opcode == 'looks_setsizeto':
            size = generate_cpp_expression(block['inputs']['SIZE'])
            lines.append(f'        Looks::setSize(target, {size});')
        elif opcode == 'looks_gotofrontback':
            front_back = block['fields']['FRONT_BACK'][0]
            lines.append(f'        Looks::goToFrontBack(target, "{front_back}");')
        elif opcode == 'looks_goforwardbackwardlayers':
            forward_backward = block['fields']['FORWARD_BACKWARD'][0]
            layers = generate_cpp_expression(block['inputs']['NUM'])
            lines.append(f'        Looks::goForwardBackwardLayers(target, "{forward_backward}", {layers});')
        # Sound
        elif opcode == 'sound_play':
            sound = generate_cpp_expression(block['inputs']['SOUND_MENU'])
            lines.append(f'        Sound::playSound(target, {sound});')
        # Sensing
        elif opcode == 'sensing_resettimer':
            lines.append(f'        Sensing::resetTimer();')
        elif opcode == 'sensing_setdragmode':
            drag_mode = block['fields']['DRAG_MODE'][0]
            lines.append(f'        Sensing::setDragMode(target, "{drag_mode}");')
        elif opcode == 'sensing_askandwait':
            question = generate_cpp_expression(block['inputs']['QUESTION'])
            lines.append(f'        Sensing::askAndWait(target, {question});')
        # Events
        elif opcode == 'event_broadcast':
            msg = generate_cpp_expression(block['inputs']['BROADCAST_INPUT'])
            lines.append('        Sequencer::startHats(HatType::WHEN_BROADCAST_RECEIVED, '
                        '{{"BROADCAST_OPTION", ' + msg + '}});')
        # Control
        elif opcode == 'control_wait':
            duration = generate_cpp_expression(block['inputs']['DURATION'])
            state_counter[0] += 1
            next_state = state_counter[0]
            lines.append(f'        thread.waitTimer = Cast::toNumber({duration});')
            lines.append('        g_redrawRequested = true;')
            lines.append(f'        thread.state = {next_state};')
            lines.append('        return ThreadStatus::YIELD;')
            lines.append(f'    case {next_state}:')
            lines.append('        if (thread.waitTimer > 0.0) return ThreadStatus::YIELD_TICK;')
        elif opcode == 'control_wait_until':
            condition = generate_cpp_expression(block['inputs']['CONDITION'])
            state_counter[0] += 1
            st = state_counter[0]
            lines.append(f'    case {st}:')
            lines.append(f'        if (!Cast::toBoolean({condition})) {{')
            lines.append(f'            thread.state = {st};')
            lines.append('            return ThreadStatus::YIELD;')
            lines.append('        }')
        elif opcode == 'control_repeat':
            state_counter[0] += 1
            loop_state = state_counter[0]
            state_counter[0] += 1
            substack_state = state_counter[0]
            state_counter[0] += 1
            after_state = state_counter[0]

            repeat_count = generate_cpp_expression(block['inputs']['TIMES'])

            lines.append(f'    case {loop_state}:')
            lines.append('        {')
            lines.append(f'            LoopFrame* frame = nullptr;')
            lines.append('            for (auto& candidate : thread.loopStack)')
            lines.append(f'                if (candidate.loopState == {loop_state})')
            lines.append('                    frame = &candidate;')
            lines.append('            if (frame == nullptr) {')
            lines.append(f'                int count = static_cast<int>(Cast::toNumber({repeat_count}));')
            lines.append(f'                thread.loopStack.push_back({{{loop_state}, count}});')
            lines.append('                frame = &thread.loopStack.back();')
            lines.append('            }')
            lines.append('            if (frame->iterations <= 0) {')
            lines.append('                for (auto it = thread.loopStack.begin(); it != thread.loopStack.end(); ++it)')
            lines.append(f'                    if (it->loopState == {loop_state}) {{')
            lines.append('                        thread.loopStack.erase(it);')
            lines.append('                        break;')
            lines.append('                    }')
            lines.append(f'                thread.state = {after_state};')
            lines.append('                return ThreadStatus::RUNNING;')
            lines.append('            }')
            lines.append(f'            thread.state = {substack_state};')
            lines.append('        }')
            lines.append('        return ThreadStatus::RUNNING;')

            lines.append(f'    case {substack_state}:')
            substack = block['inputs'].get('SUBSTACK', [])
            lines += generate_cpp_statements(substack, state_counter)
            lines.append('        for (auto& frame : thread.loopStack)')
            lines.append(f'            if (frame.loopState == {loop_state}) {{')
            lines.append('                frame.iterations--;')
            lines.append('                break;')
            lines.append('            }')
            lines.append(f'        thread.state = {loop_state};')
            lines.append('        return ThreadStatus::YIELD_TICK;')

            lines.append(f'    case {after_state}:')
        elif opcode == 'control_repeat_until':
            state_counter[0] += 1
            loop_state = state_counter[0]
            state_counter[0] += 1
            after_state = state_counter[0]
            condition = generate_cpp_expression(block['inputs']['CONDITION'])
            lines.append(f'    case {loop_state}:')
            lines.append(f'        if (Cast::toBoolean({condition})) {{')
            lines.append(f'            thread.state = {after_state};')
            lines.append('            continue;')
            lines.append('        }')
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), state_counter)
            lines.append(f'        thread.state = {loop_state};')
            lines.append('        return ThreadStatus::YIELD;')
            lines.append(f'    case {after_state}:')
        elif opcode == 'control_forever':
            state_counter[0] += 1
            loop_state = state_counter[0]
            lines.append(f'    case {loop_state}:')
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), state_counter)
            lines.append(f'        thread.state = {loop_state};')
            lines.append('        return ThreadStatus::YIELD;')
        elif opcode == 'control_if':
            state_counter[0] += 1
            true_state = state_counter[0]
            state_counter[0] += 1
            after_state = state_counter[0]
            condition = block['inputs'].get('CONDITION')
            condition = generate_cpp_expression(condition) if condition is not None else 'false'
            lines.append(f'        thread.state = Cast::toBoolean({condition}) ? {true_state} : {after_state};')
            lines.append('        continue;')
            lines.append(f'    case {true_state}:')
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), state_counter)
            lines.append(f'        thread.state = {after_state};')
            lines.append('        continue;')
            lines.append(f'    case {after_state}:')
        elif opcode == 'control_if_else':
            state_counter[0] += 1
            true_state = state_counter[0]
            state_counter[0] += 1
            false_state = state_counter[0]
            state_counter[0] += 1
            after_state = state_counter[0]
            condition = block['inputs'].get('CONDITION')
            condition = generate_cpp_expression(condition) if condition is not None else 'false'
            lines.append(f'        thread.state = Cast::toBoolean({condition}) ? {true_state} : {false_state};')
            lines.append('        continue;')
            lines.append(f'    case {true_state}:')
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), state_counter)
            lines.append(f'        thread.state = {after_state};')
            lines.append('        continue;')
            lines.append(f'    case {false_state}:')
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK2', []), state_counter)
            lines.append(f'    case {after_state}:')
        elif opcode == 'control_create_clone_of':
            clone_target = generate_cpp_expression(block['inputs']['CLONE_OPTION'])
            lines.append(f'        Control::createClone(target, {clone_target});')
        elif opcode == 'control_delete_this_clone':
            lines.append(f'        Control::deleteClone(target);')
        # Data
        elif opcode == 'data_setvariableto':
            var_name = block['fields']['VARIABLE'][0]
            value = generate_cpp_expression(block['inputs']['VALUE'])
            lines.append(f'        Data::setVariableTo(target, "{var_name}", {value});')
        elif opcode == 'data_changevariableby':
            var_name = block['fields']['VARIABLE'][0]
            value = generate_cpp_expression(block['inputs']['VALUE'])
            lines.append(f'        Data::changeVariableBy(target, "{var_name}", {value});')
        elif opcode == 'data_hidevariable':
            variable_id = block['fields']['VARIABLE'][1]
            lines.append(f'        Data::hideVariable("{variable_id}");')
        elif opcode == 'data_showvariable':
            variable_id = block['fields']['VARIABLE'][1]
            lines.append(f'        Data::showVariable("{variable_id}");')
        elif opcode == 'data_addtolist':
            list_name = block['fields']['LIST'][0]
            item = generate_cpp_expression(block['inputs']['ITEM'])
            lines.append(f'        Data::addToList(target, "{list_name}", {item});')
        elif opcode == 'data_deleteoflist':
            list_name = block['fields']['LIST'][0]
            index = generate_cpp_expression(block['inputs']['INDEX'])
            lines.append(f'        Data::deleteOfList(target, "{list_name}", {index});')
        elif opcode == 'data_deletealloflist':
            list_name = block['fields']['LIST'][0]
            lines.append(f'        Data::deleteAllOfList(target, "{list_name}");')
        elif opcode == 'data_insertatlist':
            list_name = block['fields']['LIST'][0]
            index = generate_cpp_expression(block['inputs']['INDEX'])
            item = generate_cpp_expression(block['inputs']['ITEM'])
            lines.append(f'        Data::insertAtList(target, "{list_name}", {index}, {item});')
        elif opcode == 'data_replaceitemoflist':
            list_name = block['fields']['LIST'][0]
            index = generate_cpp_expression(block['inputs']['INDEX'])
            item = generate_cpp_expression(block['inputs']['ITEM'])
            lines.append(f'        Data::replaceItemOfList(target, "{list_name}", {index}, {item});')
        elif opcode == 'data_hidelist':
            list_id = block['fields']['LIST'][1]
            lines.append(f'        Data::hideList("{list_id}");')
        elif opcode == 'data_showlist':
            list_id = block['fields']['LIST'][1]
            lines.append(f'        Data::showList("{list_id}");')
        else:
            lines.append(f'        // TODO: {opcode}')

    return lines

def generate_script_body(thread):
    state_counter = [0]
    blocks = thread
    lines = [
        '    extern double g_timer;',
        '    double& timer = g_timer;',
        '    for (;;) {',
        '    switch (thread.state) {',
        '    case 0:',
    ]
    lines += generate_cpp_statements(blocks, state_counter)
    lines += [
        '        return ThreadStatus::DONE;',
        '    }',
        '    return ThreadStatus::DONE;',
        '    }',
    ]
    return '\n'.join(lines)

def generate_threads(blocks):
    threads = []

    for block_id, block in blocks.items():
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
        # Set the values that aren't in the stage to their default values
        target['x'] = 0.0
        target['y'] = 0.0
        target['size'] = 100.0
        target['direction'] = 90.0
        target['visible'] = True
        target['draggable'] = False
        target['rotationStyle'] = 'all around'
    # Convert the rotationCenterX and rotationCenterY to doubles if they are integers
    for costume in target['costumes']:
        if isinstance(costume['rotationCenterX'], int):
            costume['rotationCenterX'] = double(costume['rotationCenterX'])
        if isinstance(costume['rotationCenterY'], int):
            costume['rotationCenterY'] = double(costume['rotationCenterY'])

    threads = generate_threads(target['blocks'])
    script_bodies = [
        generate_script_body(thread['blocks'])
        for thread in threads
    ]

    template = template_env.get_template('sprite.cpp.jinja')
    return template.render(
        target=target,
        sprite_index=index,
        value_to_cpp=value_to_cpp,
        threads=threads,
        script_bodies=script_bodies
    )

def generate_register_cpp(targets):
    # Load the template
    template = template_env.get_template('register.cpp.jinja')
    return template.render(targets=targets)

def cpp_string(value):
    return str(value).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')

def match_fields_to_cpp(match_fields):
    entries = []
    for field_name, field_value in match_fields.items():
        entries.append(f'{{"{cpp_string(field_name)}", "{cpp_string(field_value)}"}}')
    if not entries:
        return '{}'
    return 'std::unordered_map<std::string, std::string>{' + ', '.join(entries) + '}'

# Register Python helpers used by Jinja templates
template_env.filters['match_fields_to_cpp'] = match_fields_to_cpp