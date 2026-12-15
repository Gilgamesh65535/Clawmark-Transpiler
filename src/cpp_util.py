def cpp_string(value):
    '''Escapes text so it can sit between double quotes in C++'''
    out = []
    for ch in str(value):
        if ch == '\\':   out.append('\\\\')
        elif ch == '"':  out.append('\\"')
        elif ch == '\n': out.append('\\n')
        elif ch == '\r': out.append('\\r')
        elif ch == '\t': out.append('\\t')
        elif ord(ch) < 0x20 or ord(ch) == 0x7f:
            out.append(f'\\{ord(ch):03o}')  # Octal, 3 digits: safe, unlike \x which eats following hex digits
        else:
            out.append(ch)
    return ''.join(out).replace('??', '?\\?')  # Avoids trigraph surprises in strict older C++ modes

def cpp_str(value):
    '''The full quoted literal, quotes included'''
    return f'"{cpp_string(value)}"'