import re
from expression_generator import generate_cpp_expression

from cpp_util import cpp_str

def sanitize_cpp_name(name):
    '''Turns a Scratch parameter name into a valid C++ identifier.'''
    return re.sub(r'[^a-zA-Z0-9_]', '_', name).strip('_') or 'param'

def generate_cpp_statements(blocks, all_blocks, state_counter, procedures):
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
            towards = generate_cpp_expression(block['inputs']['TOWARDS'])
            lines.append(f'        Motion::pointTowards(target, {towards});')
        elif opcode == 'motion_glidesecstoxy':
            secs = generate_cpp_expression(block['inputs']['SECS'])
            x = generate_cpp_expression(block['inputs']['X'])
            y = generate_cpp_expression(block['inputs']['Y'])
            lines.append(f'        Motion::glide(target, {secs}, {x}, {y});')
        elif opcode == 'motion_glideto':
            secs = generate_cpp_expression(block['inputs']['SECS'])
            to = generate_cpp_expression(block['inputs']['TO'])
            lines.append(f'        Motion::glideTo(target, {secs}, {to});')
        elif opcode == 'motion_ifonedgebounce':
            lines.append(f'        Motion::ifOnEdgeBounce(target);')
        elif opcode == 'motion_setrotationstyle':
            fields = block.get('fields', {})
            style = fields['STYLE'][0]
            style_enum = {
                'all around': 'RotationStyle::ALL_AROUND',
                'left-right': 'RotationStyle::LEFT_RIGHT',
                "don't rotate": 'RotationStyle::DONT_ROTATE',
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
            lines.append(f'        Looks::changeEffect(target, {cpp_str(effect)}, {change});')
        elif opcode == 'looks_seteffectto':
            effect = block['fields']['EFFECT'][0]
            value = generate_cpp_expression(block['inputs']['VALUE'])
            lines.append(f'        Looks::setEffect(target, {cpp_str(effect)}, {value});')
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
            lines.append(f'        Looks::goToFrontBack(target, {cpp_str(front_back)});')
        elif opcode == 'looks_goforwardbackwardlayers':
            forward_backward = block['fields']['FORWARD_BACKWARD'][0]
            layers = generate_cpp_expression(block['inputs']['NUM'])
            lines.append(f'        Looks::goForwardBackwardLayers(target, {cpp_str(forward_backward)}, {layers});')

        # Sound
        elif opcode == 'sound_play':
            sound = generate_cpp_expression(block['inputs']['SOUND_MENU'])
            lines.append(f'        Sound::playSound(target, {sound});')

        # Sensing
        elif opcode == 'sensing_resettimer':
            lines.append(f'        Sensing::resetTimer();')
        elif opcode == 'sensing_setdragmode':
            drag_mode = block['fields']['DRAG_MODE'][0]
            lines.append(f'        Sensing::setDragMode(target, {cpp_str(drag_mode)});')
        elif opcode == 'sensing_askandwait':
            question = generate_cpp_expression(block['inputs']['QUESTION'])
            lines.append(f'        Sensing::askAndWait(target, {question});')

        # Events
        elif opcode == 'event_broadcast':
            msg = generate_cpp_expression(block['inputs']['BROADCAST_INPUT'])
            lines.append('        Event::broadcast(' + msg + ');')
        elif opcode == 'event_broadcastandwait':
            msg = generate_cpp_expression(block['inputs']['BROADCAST_INPUT'])
            state_counter[0] += 1
            reentry = state_counter[0]
            lines.append(f'    case {reentry}:')
            lines.append(f'        {{')
            lines.append(f'            ThreadStatus baw = Event::broadcastAndWait(thread, {msg});')
            lines.append(f'            if (baw != ThreadStatus::RUNNING) {{')
            lines.append(f'                thread.state = {reentry};')
            lines.append(f'                return baw;')
            lines.append('            }')
            lines.append(f'        }}')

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
            lines.append('            if (thread.warpShouldContinue()) continue;')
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
            lines.append(f'                int count = static_cast<int>(std::round(Cast::toNumber({repeat_count})));')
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
            lines.append('                continue;')
            lines.append('            }')
            lines.append(f'            thread.state = {substack_state};')
            lines.append('        }')
            lines.append('        continue;')
            lines.append(f'    case {substack_state}:')
            substack = block['inputs'].get('SUBSTACK', [])
            lines += generate_cpp_statements(substack, all_blocks, state_counter, procedures)
            lines.append('        for (auto& frame : thread.loopStack)')
            lines.append(f'            if (frame.loopState == {loop_state}) {{')
            lines.append('                frame.iterations--;')
            lines.append('                break;')
            lines.append('            }')
            lines.append(f'        thread.state = {loop_state};')
            lines.append('        if (thread.warpShouldContinue()) continue;')  # Warp mode: no yield between iterations
            lines.append('        return ThreadStatus::YIELD;')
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
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), all_blocks, state_counter, procedures)
            lines.append(f'        thread.state = {loop_state};')
            lines.append('        if (thread.warpShouldContinue()) continue;')  # Warp mode: no yield between iterations
            lines.append('        return ThreadStatus::YIELD;')
            lines.append(f'    case {after_state}:')
        elif opcode == 'control_while':  # The weirdest Scratch block. It doesn't show up in the editor, and its basically the opposite of repeat until
            state_counter[0] += 1
            loop_state = state_counter[0]
            state_counter[0] += 1
            after_state = state_counter[0]
            condition = generate_cpp_expression(block['inputs']['CONDITION'])
            lines.append(f'    case {loop_state}:')
            lines.append(f'        if (!Cast::toBoolean({condition})) {{')
            lines.append(f'            thread.state = {after_state};')
            lines.append('            continue;')
            lines.append('        }')
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), all_blocks, state_counter, procedures)
            lines.append(f'        thread.state = {loop_state};')
            lines.append('        if (thread.warpShouldContinue()) continue;')  # Warp mode: no yield between iterations
            lines.append('        return ThreadStatus::YIELD;')
            lines.append(f'    case {after_state}:')
        elif opcode == 'control_forever':
            state_counter[0] += 1
            loop_state = state_counter[0]
            lines.append(f'    case {loop_state}:')
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), all_blocks, state_counter, procedures)
            lines.append(f'        thread.state = {loop_state};')
            lines.append('        if (thread.warpShouldContinue()) continue;')  # Warp mode: no yield between iterations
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
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), all_blocks, state_counter, procedures)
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
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK', []), all_blocks, state_counter, procedures)
            lines.append(f'        thread.state = {after_state};')
            lines.append('        continue;')
            lines.append(f'    case {false_state}:')
            lines += generate_cpp_statements(block['inputs'].get('SUBSTACK2', []), all_blocks, state_counter, procedures)
            lines.append(f'    case {after_state}:')
        elif opcode == 'control_stop':
            stop_option = block['fields']['STOP_OPTION'][0]
            lines.append(f'        Control::stop(thread, std::string({cpp_str(stop_option)}));')
            lines.append(f'        return ThreadStatus::DONE;')
        elif opcode == 'control_create_clone_of':
            clone_target = generate_cpp_expression(block['inputs']['CLONE_OPTION'])
            lines.append(f'        Control::createClone(target, {clone_target});')
        elif opcode == 'control_delete_this_clone':
            lines.append(f'        Control::deleteClone(target);')

        # Data
        elif opcode == 'data_setvariableto':
            var_id = block['fields']['VARIABLE'][1]
            value = generate_cpp_expression(block['inputs']['VALUE'])
            lines.append(f'        Data::setVariableTo(target, {cpp_str(var_id)}, {value});')
        elif opcode == 'data_changevariableby':
            var_id = block['fields']['VARIABLE'][1]
            value = generate_cpp_expression(block['inputs']['VALUE'])
            lines.append(f'        Data::changeVariableBy(target, {cpp_str(var_id)}, {value});')
        elif opcode == 'data_hidevariable':
            variable_id = block['fields']['VARIABLE'][1]
            lines.append(f'        Data::hideVariable({cpp_str(variable_id)});')
        elif opcode == 'data_showvariable':
            variable_id = block['fields']['VARIABLE'][1]
            lines.append(f'        Data::showVariable({cpp_str(variable_id)});')
        elif opcode == 'data_addtolist':
            list_id = block['fields']['LIST'][1]
            item = generate_cpp_expression(block['inputs']['ITEM'])
            lines.append(f'        Data::addToList(target, {cpp_str(list_id)}, {item});')
        elif opcode == 'data_deleteoflist':
            list_id = block['fields']['LIST'][1]
            index = generate_cpp_expression(block['inputs']['INDEX'])
            lines.append(f'        Data::deleteOfList(target, {cpp_str(list_id)}, {index});')
        elif opcode == 'data_deletealloflist':
            list_id = block['fields']['LIST'][1]
            lines.append(f'        Data::deleteAllOfList(target, {cpp_str(list_id)});')
        elif opcode == 'data_insertatlist':
            list_id = block['fields']['LIST'][1]
            index = generate_cpp_expression(block['inputs']['INDEX'])
            item = generate_cpp_expression(block['inputs']['ITEM'])
            lines.append(f'        Data::insertAtList(target, {cpp_str(list_id)}, {index}, {item});')
        elif opcode == 'data_replaceitemoflist':
            list_id = block['fields']['LIST'][1]
            index = generate_cpp_expression(block['inputs']['INDEX'])
            item = generate_cpp_expression(block['inputs']['ITEM'])
            lines.append(f'        Data::replaceItemOfList(target, {cpp_str(list_id)}, {index}, {item});')
        elif opcode == 'data_hidelist':
            list_id = block['fields']['LIST'][1]
            lines.append(f'        Data::hideList({cpp_str(list_id)});')
        elif opcode == 'data_showlist':
            list_id = block['fields']['LIST'][1]
            lines.append(f'        Data::showList({cpp_str(list_id)});')

        # Procedures
        elif opcode == 'procedures_call':
            proc = procedures.get(block['mutation']['proccode'])
            if proc is None:
                lines.append('        // procedure not found (Scratch does nothing here)')
            else:
                state_counter[0] += 1
                resume = state_counter[0]
                args = []
                for arg_id, kind in zip(proc['arg_ids'], proc['kinds']):   # the callee's order
                    inp = block.get('inputs', {}).get(arg_id)
                    if inp is not None:
                        args.append(generate_cpp_expression(inp))
                    else:
                        args.append('false' if kind == '%b' else 'std::string("")')
                warp = 'true' if proc.get('warp') else 'false'
                lines.append(f'        Procedures::call(thread, {proc["fn_name"]}, {resume}, {{{", ".join(args)}}}, {warp});')
                lines.append('        return ThreadStatus::RUNNING;')
                lines.append(f'    case {resume}:')

        # Pen
        elif opcode == 'pen_stamp':
            lines.append(f'        Pen::stamp(target);')

        else:
            lines.append(f'        // TODO: {opcode}')

    return lines