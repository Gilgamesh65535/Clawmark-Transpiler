import json
import zipfile

if __name__ == '__main__':
    sb3 = input('Enter the path to the .sb3 file: ')

    opcode_set = set()

    with zipfile.ZipFile(sb3, 'r') as archive:
        with archive.open('project.json') as project_file:
            project = json.load(project_file)

    for target in project['targets']:
        for block_id, block in target['blocks'].items():
            if isinstance(block, dict) and 'opcode' in block:
                opcode_set.add(block['opcode'])

    print('Unique opcodes found in the project:')
    for opcode in sorted(opcode_set):
        print(opcode)