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
        operand = block.get('inputs', {}).get('OPERAND')
        if operand is None:
            return 'false'
        return f'Operators::not_({generate_cpp_expression(operand)})'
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
        item = generate_cpp_expression(block['inputs']['ITEM'])
        return f'Data::getItemNumOfList(target, "{list_name}", {item})'
    elif opcode == 'data_lengthoflist':
        list_name = block['fields']['LIST'][0]
        return f'Data::lengthOfList(target, "{list_name}")'
    elif opcode == 'data_listcontainsitem':
        list_name = block['fields']['LIST'][0]
        item = generate_cpp_expression(block['inputs']['ITEM'])
        return f'Data::listContainsItem(target, "{list_name}", {item})'

    # Procedures
    elif opcode in ('argument_reporter_string_number', 'argument_reporter_boolean'):
        name = block['fields']['VALUE'][0]
        if name in current_params:
            return f'thread.params[{current_params.index(name)}]'
        return '0.0'   # Scratch gives 0 when the name isn't a parameter of the current procedure

    else:
        return f'0.0  // TODO: expression {opcode}'