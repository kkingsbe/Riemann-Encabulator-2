"""Open instruction vocabulary with an explicit local expansion bound."""
from copy import deepcopy

from ..library import digest, require

LIMIT = 16
KIND = 'register-block-v1'


def rotate(byte, shift):
    """Rename operand slots together. Flip operations have no operand."""
    return byte if byte % 8 < 2 else (byte & ~24) | (((byte//8+shift) % 4) << 3)


def base(code):
    return next(((x//8) % 4 for x in code if x % 8 >= 2), 0)


def rename(token, shift):
    if type(token) is int:
        return rotate(token, shift)
    return [token[0], (token[1]+shift) % 4]


def normalize(tokens, code):
    original = base(code)
    return [rename(t, -original) for t in tokens], original


class Vocabulary:
    """A call is [definition hash, register shift]. All four expansions are checked."""
    def __init__(self):
        self.records, self.images, self.index, self.depths = {}, {}, {}, {}

    def expand(self, program):
        require(type(program) is list and 1 <= len(program) <= LIMIT, 'bad length')
        code = []
        for token in program:
            if type(token) is int:
                require(0 <= token < 256, 'invalid byte')
                code.append(token)
            else:
                require(type(token) is list and len(token) == 2 and type(token[0]) is str
                        and token[0] in self.images and type(token[1]) is int
                        and 0 <= token[1] < 4, 'invalid instruction')
                code.extend(self.images[token[0]][token[1]])
            require(len(code) <= LIMIT, 'expansion budget exceeded')
        return code

    def parse(self, code):
        """Longest admitted match. Learned calls are tokens in the next mining pass."""
        result, i = [], 0
        while i < len(code):
            for j in range(min(i+LIMIT, len(code)), i+1, -1):
                call = self.index.get(tuple(code[i:j]))
                if call:
                    result.append(list(call))
                    i = j
                    break
            else:
                result.append(code[i])
                i += 1
        require(self.expand(result) == code, 'lossy compression')
        return result

    def definition(self, tokens):
        require(2 <= len(tokens) <= 3, 'expected recurring pair or triple')
        flat = self.expand(tokens)
        normalized, shift = normalize(tokens, flat)
        return dict(kind=KIND, tokens=normalized, expansion=self.expand(normalized)), shift

    def admit(self, key, body):
        from .checker import certify
        require(type(body) is dict and digest(body) == key and key not in self.records,
                'changed or duplicate instruction')
        require(set(body) == {'kind', 'tokens', 'expansion'} and body['kind'] == KIND
                and type(body['tokens']) is list and 2 <= len(body['tokens']) <= 3,
                'bad definition')
        code = self.expand(body['tokens'])
        require(not base(code) and tuple(code) not in self.index, 'noncanonical or duplicate effect')
        images = [[rotate(x, s) for x in code] for s in range(4)]
        certify(body, self.records, images)
        self.depths[key] = 1+max((self.depths[t[0]] for t in body['tokens']
                                 if type(t) is list), default=0)
        self.records[key] = deepcopy(body)
        self.images[key] = images
        for s, image in enumerate(images):
            self.index.setdefault(tuple(image), (key, s))

    def export(self):
        return dict(type=KIND, definitions=deepcopy([[k, v] for k, v in self.records.items()]))

    @classmethod
    def load(cls, doc):
        require(type(doc) is dict and set(doc) == {'type', 'definitions'} and
                doc['type'] == KIND and type(doc['definitions']) is list, 'wrong archive')
        lib = cls()
        for key, body in doc['definitions']:
            lib.admit(key, body)
        require(digest(lib.export()) == digest(doc), 'noncanonical archive')
        return lib
