"""Finitely presented groups for GroupsMath.

Words are written with lowercase letters for generators and uppercase letters
for their inverses ("A" is a^-1). The parser also understands powers "a^3",
"a^{-1}", parentheses "(ab)^2", commutators "[a,b]" and equations "ab = ba".
The letter e (and "1") always means the identity.

The engine is Todd-Coxeter coset enumeration. The word problem is undecidable
in general, so an enumeration can fail for infinite (or very large) groups.
"""
import re
from itertools import product

from .core import *
from .core import __errorcolor__, _subset, _reset_renaming, _subgroup_generated_by

#################### WARNINGS ####################

print("\033[33m[!] WARNING: The library 'groupsmath.presentations' is under development and it might produce errors.\033[0m")

_LETTERS = "abcdfghijklmnopqrstuvwxyz"      # every lowercase letter except e


#################### EXCEPTIONS ####################

class EnumerationError(OverflowError):
    """Coset enumeration exceeded its limit."""

class InfiniteGroupError(EnumerationError):
    """The group has been proven to be infinite."""


#################### WORDS ####################

def _free_reduce(s):
    stack = []
    for c in s:
        if stack and stack[-1] == c.swapcase():
            stack.pop()
        else:
            stack.append(c)
    return "".join(stack)

def _invert(s):
    return s[::-1].swapcase()

def _parse(text):
    """Turns an expression such as "[a,b]^2 c^-1" into a freely reduced string."""
    tokens = re.findall(r"\^\s*\{\s*-?\d+\s*\}|\^\s*-?\d+|\S", text)
    pos = 0

    def expression(stop):
        nonlocal pos
        out = ""
        while pos < len(tokens) and tokens[pos] not in stop:
            t = tokens[pos]
            pos += 1
            if t == "*":
                continue
            if t == "(":
                atom = expression(")")
                expect(")")
            elif t == "[":
                x = expression(",")
                expect(",")
                y = expression("]")
                expect("]")
                atom = x + y + _invert(x) + _invert(y)
            elif t in ("e", "1"):
                atom = ""
            elif len(t) == 1 and t.lower() in _LETTERS:
                atom = t
            else:
                raise ValueError(__errorcolor__ + f"Unexpected '{t}' in word '{text}'")
            while pos < len(tokens) and tokens[pos].startswith("^") and len(tokens[pos]) > 1:
                k = int(tokens[pos].strip("^ {}"))
                atom = atom * k if k >= 0 else _invert(atom) * -k
                pos += 1
            out += atom
        return out

    def expect(symbol):
        nonlocal pos
        if pos >= len(tokens) or tokens[pos] != symbol:
            raise ValueError(__errorcolor__ + f"Missing '{symbol}' in word '{text}'")
        pos += 1

    result = expression("")
    return _free_reduce(result)

def _compact(s):
    """"aaBabab" -> readable form such as "a^{2}b^{-1}..." or "(ab)^{3}"."""
    if not s:
        return "e"
    n = len(s)
    for p in range(2, n // 2 + 1):
        if n % p == 0 and s == s[:p] * (n // p) and len(set(s[:p])) > 1:
            return f"({_compact(s[:p])})^{{{n // p}}}"
    out = ""
    for match in re.finditer(r"(.)\1*", s):
        c, k = match.group(1), len(match.group(0))
        if c.isupper():
            k = -k
        out += c.lower() if k == 1 else f"{c.lower()}^{{{k}}}"
    return out


class Word:
    """A freely reduced word in a free group."""

    def __init__(self, word="", _skip_validation=False):
        if isinstance(word, Word):
            word = word.word
        if not isinstance(word, str):
            raise ValueError(__errorcolor__ + "The word has to be a string.")
        self.word = word if _skip_validation else _parse(word)
        self.characters = list(self.word)

    def __mul__(self, other):
        return Word(_free_reduce(self.word + Word(other).word), True)

    def __rmul__(self, other):
        return Word(other) * self

    def __pow__(self, n):
        base = self.word if n >= 0 else _invert(self.word)
        return Word(_free_reduce(base * abs(n)), True)

    def inverse(self):
        return Word(_invert(self.word), True)

    def __invert__(self):
        return self.inverse()

    def __eq__(self, other):
        if not isinstance(other, Word):
            return NotImplemented
        return self.word == other.word

    def __hash__(self):
        return hash(self.word)

    def __len__(self):
        return len(self.word)

    def compact(self):
        return _compact(self.word)

    def __str__(self):
        return self.word or "e"

    def __repr__(self):
        return f"Word('{self}')"


#################### TODD-COXETER ####################

def _todd_coxeter(ngens, relators, subgroup, max_cosets):
    """
    HLT coset enumeration. Column 2i is generator i and 2i+1 its inverse.
    Returns the coset table, renumbered in shortlex order (coset 0 = subgroup),
    together with the shortest word reaching each coset.
    """
    ncols = 2 * ngens
    table = [[None] * ncols]
    parent = [0]

    def find(c):
        while parent[c] != c:
            parent[c] = parent[parent[c]]
            c = parent[c]
        return c

    def define(c, x):
        if len(table) >= max_cosets:
            raise EnumerationError(
                __errorcolor__ + f"Enumeration exceeded {max_cosets} cosets: the group "
                "(or index) may be infinite, or you need a larger max_cosets.")
        d = len(table)
        table.append([None] * ncols)
        parent.append(d)
        table[c][x] = d
        table[d][x ^ 1] = c

    def coincidence(a, b):
        dead = []

        def merge(i, j):
            i, j = find(i), find(j)
            if i != j:
                i, j = min(i, j), max(i, j)
                parent[j] = i
                dead.append(j)

        merge(a, b)
        for g in dead:              # the list grows while it is traversed
            for x in range(ncols):
                d = table[g][x]
                if d is None:
                    continue
                table[d][x ^ 1] = None
                m, n = find(g), find(d)
                if table[m][x] is not None:
                    merge(n, table[m][x])
                elif table[n][x ^ 1] is not None:
                    merge(m, table[n][x ^ 1])
                else:
                    table[m][x] = n
                    table[n][x ^ 1] = m

    def scan_and_fill(c, w):
        f, i, b, j = c, 0, c, len(w) - 1
        while True:
            while i <= j and table[f][w[i]] is not None:
                f, i = table[f][w[i]], i + 1
            if i > j:
                if f != b:
                    coincidence(f, b)
                return
            while j >= i and table[b][w[j] ^ 1] is not None:
                b, j = table[b][w[j] ^ 1], j - 1
            if j < i:
                coincidence(f, b)
                return
            if j == i:
                table[f][w[i]] = b
                table[b][w[i] ^ 1] = f
                return
            define(f, w[i])

    for w in subgroup:
        if w:
            scan_and_fill(0, w)
    c = 0
    while c < len(table):
        for w in relators:
            if parent[c] != c:
                break
            scan_and_fill(c, w)
        if parent[c] == c:
            for x in range(ncols):
                if table[c][x] is None:
                    define(c, x)
        c += 1

    # Compress and renumber by breadth-first search
    order, number, words = [0], {0: 0}, [()]
    for i, c in enumerate(order):
        for x in range(ncols):
            d = find(table[c][x])
            if d not in number:
                number[d] = len(order)
                order.append(d)
                words.append(words[i] + (x,))
    return [[number[find(d)] for d in table[c]] for c in order], words


def _smith_invariants(rows, ncols):
    """Invariant factors of Z^ncols / <rows>. A 0 stands for a factor Z."""
    m = [list(r) for r in rows if any(r)]
    diagonal = []
    while m and m[0]:
        nonzero = [(abs(v), i, j) for i, r in enumerate(m) for j, v in enumerate(r) if v]
        if not nonzero:
            break
        _, i, j = min(nonzero)
        p = m[i][j]
        for k in range(len(m)):                 # clear the pivot column
            if k != i:
                q = m[k][j] // p
                m[k] = [a - q * b for a, b in zip(m[k], m[i])]
        for l in range(len(m[0])):              # clear the pivot row
            if l != j:
                q = m[i][l] // p
                for r in m:
                    r[l] -= q * r[j]
        if any(m[i][l] for l in range(len(m[0])) if l != j) or \
           any(m[k][j] for k in range(len(m)) if k != i):
            continue                            # smaller remainders: pivot again
        bad = next((r for r in m if any(v % p for v in r)), None)
        if bad is not None:                     # the pivot must divide everything
            m[i] = [a + b for a, b in zip(m[i], bad)]
            continue
        diagonal.append(abs(p))
        m = [r[:j] + r[j + 1:] for k, r in enumerate(m) if k != i]
    return [d for d in diagonal if d > 1] + [0] * (ncols - len(diagonal))


#################### PRESENTED GROUPS ####################

class PresentedGroup(Group):
    """
    Group given by generators and relations.

        G = PresentedGroup("r,s", ["r^4", "s^2", "srs = r^-1"])
        G = PresentedGroup.from_string("<a,b | a^2, b^3, (ab)^5>")

    Elements are strings in shortlex normal form, such as "e" or "a^{2}b".
    Every method of CayleyGroup (center, subgroups, hasse_diagram...) is also
    available when the group is finite.
    """

    def __init__(self, generators, relations=(), max_cosets=200_000):
        if isinstance(generators, str):
            generators = (
                re.findall(r"[^\s,]+", generators)
                if ("," in generators or " " in generators or "\t" in generators)
                else list(generators)
            )
        names = [str(g).strip() for g in generators]
        for g in names:
            if len(g) != 1 or g not in _LETTERS:
                raise ValueError(__errorcolor__ + "Generators must be single lowercase "
                                 f"Latin letters other than 'e'. Invalid: '{g}'")
        if len(set(names)) != len(names):
            raise ValueError(__errorcolor__ + "Duplicate generator.")
        self.generators_names = names
        self.max_cosets = max_cosets
        self._columns = {}
        for i, g in enumerate(names):
            self._columns[g] = 2 * i
            self._columns[g.upper()] = 2 * i + 1

        self.relations = []
        if isinstance(relations, str):
            relations = [relations]
        for relation in relations:
            sides = str(relation).split("=")
            words = [self._to_word(s) for s in sides]
            if len(words) == 1:
                words.append(Word())
            for left, right in zip(words, words[1:]):
                relator = left * right.inverse()
                if relator.word and relator not in self.relations:
                    self.relations.append(relator)

        self._data = None       # (coset table, words, names)
        self._cayley_cache = None

    # ----------------------------- constructors -----------------------------

    @classmethod
    def from_string(cls, text, **kwargs):
        """Reads "<a,b | a^2, b^3, (ab)^5>"."""
        body = text.strip().strip("<>〈〉⟨⟩")
        gens, _, rels = body.partition("|")
        relations, depth, current = [], 0, ""
        for c in rels:                  # commas inside [a,b] do not separate
            depth += (c in "([") - (c in ")]")
            if c == "," and depth == 0:
                relations.append(current)
                current = ""
            else:
                current += c
        relations.append(current)
        return cls(gens, [r for r in relations if r.strip()], **kwargs)

    @classmethod
    def from_group(cls, group):
        """Finds a presentation of a finite CayleyGroup or ExplicitGroup."""
        G = group.toCayleyGroup() if hasattr(group, "toCayleyGroup") else group
        gens = [G._dict[g] for g in G.generators()]
        if len(gens) > len(_LETTERS):
            raise ValueError(__errorcolor__ + "Too many generators.")
        letters = _LETTERS[:len(gens)]
        identity = G._dict[G.identity()]
        words, queue, candidates = {identity: ""}, [identity], []
        for x in queue:
            for letter, g in zip(letters, gens):
                y = G.cayley[x][g]
                if y not in words:
                    words[y] = words[x] + letter
                    queue.append(y)
        # Cyclically reduced loops of the Cayley graph, plus powers of short words
        for x in queue:
            for letter, g in zip(letters, gens):
                r = _free_reduce(words[x] + letter + _invert(words[G.cayley[x][g]]))
                while len(r) > 1 and r[0] == r[-1].swapcase():
                    r = r[1:-1]
                if r:
                    candidates.append(r)
        orders = G.element_orders()
        short = list(letters) + [a + b for a in letters for b in letters if a < b]
        for w in short:
            x = identity
            for c in w:
                x = G.cayley[x][gens[letters.index(c)]]
            candidates.append(w * orders[x])
        candidates.sort(key=lambda r: (len(r), r))

        limit = 30 * G.order() + 200

        def presents(relators):
            try:
                return cls(letters, relators, max_cosets=limit).order() == G.order()
            except EnumerationError:
                return False

        chosen = []
        for r in candidates:
            if presents(chosen):
                break
            try:    # skip relators that already follow from the chosen ones
                if cls(letters, chosen, max_cosets=limit).reduce(r) == "e":
                    continue
            except EnumerationError:
                pass
            chosen.append(r)
        for r in sorted(chosen, key=len, reverse=True):     # drop redundant ones
            rest = [s for s in chosen if s != r]
            if presents(rest):
                chosen = rest
        return cls(letters, chosen)

    @classmethod
    def free(cls, rank):
        return cls(_LETTERS[:rank])

    @classmethod
    def abelian(cls, *orders):
        """Product of cyclic groups; order 0 means Z."""
        g = _LETTERS[:len(orders)]
        rels = [f"{x}^{n}" for x, n in zip(g, orders) if n]
        rels += [f"[{x},{y}]" for i, x in enumerate(g) for y in g[i + 1:]]
        return cls(g, rels)

    @classmethod
    def cyclic(cls, n):
        return cls("r", [f"r^{n}"])

    @classmethod
    def dihedral(cls, n):
        """Dihedral group of order 2n."""
        return cls("r,s", [f"r^{n}", "s^2", "(sr)^2"])

    @classmethod
    def dicyclic(cls, n):
        """Dicyclic group of order 4n (n = 2 gives the quaternion group)."""
        return cls("a,x", [f"a^{2 * n}", f"x^2 = a^{n}", "x^-1 a x = a^-1"])

    @classmethod
    def quaternion(cls):
        return cls.dicyclic(2)

    @classmethod
    def symmetric(cls, n):
        """Coxeter presentation of S_n (the generators are adjacent swaps)."""
        g = _LETTERS[:n - 1]
        rels = [f"{x}^2" for x in g]
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                rels.append(f"({g[i]}{g[j]})^{3 if j == i + 1 else 2}")
        return cls(g, rels)

    @classmethod
    def triangle(cls, l, m, n):
        """Von Dyck group <a,b | a^l, b^m, (ab)^n>."""
        return cls("a,b", [f"a^{l}", f"b^{m}", f"(ab)^{n}"])

    # ------------------------------- internals ------------------------------

    def _to_word(self, element):
        if not isinstance(element, (str, Word)):
            raise TypeError(__errorcolor__ + f"Element must be a Word or str, got {type(element).__name__}")
        w = Word(element)
        for c in w.word:
            if c not in self._columns:
                raise ValueError(__errorcolor__ + f"'{c}' is not a generator of this group.")
        return w

    def _cols(self, w):
        return [self._columns[c] for c in w.word]

    def _word_from_cols(self, cols):
        return "".join(self.generators_names[x // 2].upper() if x % 2
                       else self.generators_names[x // 2] for x in cols)

    def _enumerate(self, subgroup=(), max_cosets=None):
        return _todd_coxeter(len(self.generators_names),
                             [self._cols(r) for r in self.relations],
                             [self._cols(w) for w in subgroup],
                             max_cosets or self.max_cosets)

    def _solve(self):
        if self._data is None:
            if 0 in self.abelian_invariants():
                raise InfiniteGroupError(__errorcolor__ + "The group is infinite "
                                         "(its abelianization contains a copy of Z).")
            table, words = self._enumerate()
            names = [_compact(self._word_from_cols(w)) for w in words]
            self._data = (table, words, names)
        return self._data

    def _trace(self, start, w):
        table = self._solve()[0]
        for x in self._cols(w):
            start = table[start][x]
        return start

    # ------------------------------ elements --------------------------------

    def reduce(self, element):
        """Normal form: the shortlex smallest word equal to the element."""
        w = self._to_word(element)
        if not self.relations:          # free group
            return w.compact()
        return self._solve()[2][self._trace(0, w)]

    def are_equal(self, a, b):
        return self.reduce(a) == self.reduce(b)

    def operation(self, a, b):
        return self.reduce(self._to_word(a) * self._to_word(b))

    def identity(self):
        return "e"

    def inverse(self, a):
        return self.reduce(~self._to_word(a))

    def element_order(self, a):
        w = self._cols(self._to_word(a))
        table = self._solve()[0]
        c, k = 0, 0
        while True:
            for x in w:
                c = table[c][x]
            k += 1
            if c == 0:
                return k

    @property
    def elements(self):
        return list(self._solve()[2])

    def __contains__(self, element):
        try:
            self._to_word(element)
            return True
        except (ValueError, TypeError):
            return False

    # ------------------------------ invariants ------------------------------

    def order(self):
        return len(self._solve()[0])

    def __len__(self):
        return self.order()

    def __bool__(self):
        return True

    def is_finite(self):
        """True, False, or None when it cannot be decided with max_cosets."""
        try:
            self._solve()
            return True
        except InfiniteGroupError:
            return False
        except EnumerationError:
            return None

    def abelian_invariants(self):
        """Invariants of G/[G,G], e.g. [2, 4, 0] means C2 x C4 x Z."""
        rows = [[r.word.count(g) - r.word.count(g.upper()) for g in self.generators_names]
                for r in self.relations]
        return _smith_invariants(rows, len(self.generators_names))

    # ------------------------------ subgroups -------------------------------

    def index(self, generators):
        """Index of <generators>. It also works in many infinite groups."""
        return len(self._enumerate([self._to_word(g) for g in generators])[0])

    def coset_action(self, generators):
        """Permutation of the right cosets of <generators> given by each generator."""
        table, _ = self._enumerate([self._to_word(g) for g in generators])
        return {g: tuple(row[2 * i] for row in table)
                for i, g in enumerate(self.generators_names)}

    def _cayley_subgroup(self, indices):
        G = self.toCayleyGroup()
        indices = sorted(indices)       # the identity (index 0) stays first
        sub = CayleyGroup(_reset_renaming(_subset(G.cayley, indices)),
                          [G.elements[i] for i in indices], _skip_validation=True)
        return CayleySubgroup(sub, G)

    def subgroup(self, generators):
        """The subgroup generated by some words, as a CayleySubgroup."""
        G = self.toCayleyGroup()
        gens = [G._dict[self.reduce(g)] for g in generators]
        return self._cayley_subgroup({0, *_subgroup_generated_by(G.cayley, gens)})

    def normal_closure(self, words):
        """Smallest normal subgroup containing the words."""
        conjugates = {c for w in words for c in self.conjugacy_class(w)}
        return self.subgroup(conjugates)

    def centralizer(self, element):
        return self.toCayleyGroup().centralizer(self.reduce(element))

    def conjugacy_class(self, element):
        return self.toCayleyGroup().conjugacy_class(self.reduce(element))

    def commutator(self, a, b):
        return self.reduce(Word(f"[{self._to_word(a)},{self._to_word(b)}]"))

    def generates(self, subset):
        return len(self.subgroup(subset)) == self.order()

    def center(self):
        G = self.toCayleyGroup()
        return [G.elements[i] for i in G.center()]

    # --------------------------- new presentations --------------------------

    def quotient_by(self, *relations):
        """Adds relations: G / <<relations>>. Works for infinite groups too."""
        return PresentedGroup(self.generators_names,
                              [r.word for r in self.relations] + list(relations),
                              self.max_cosets)

    def abelianized(self):
        g = self.generators_names
        return self.quotient_by(*[f"[{x},{y}]" for i, x in enumerate(g) for y in g[i + 1:]])

    def _joined(self, other):
        """Generators and relators of both groups, renaming clashing letters."""
        used = list(self.generators_names)
        rename = {}
        for g in other.generators_names:
            new = g if g not in used else next((c for c in _LETTERS
                  if c not in used and c not in other.generators_names), None)
            if new is None:
                raise ValueError(__errorcolor__ + "Not enough letters.")
            used.append(new)
            rename[g], rename[g.upper()] = new, new.upper()
        second = ["".join(rename[c] for c in r.word) for r in other.relations]
        return used, [r.word for r in self.relations] + second

    def free_product(self, other):
        return PresentedGroup(*self._joined(other))

    def direct_product(self, other):
        gens, rels = self._joined(other)
        n = len(self.generators_names)
        rels += [f"[{x},{y}]" for x in gens[:n] for y in gens[n:]]
        return PresentedGroup(gens, rels)

    # ----------------------------- homomorphisms ----------------------------

    def homomorphisms(self, target, surjective=False, max_search=1_000_000):
        """
        All homomorphisms into a finite group, as {generator: image} dicts.
        This group may be infinite.
        """
        if isinstance(target, PresentedGroup):
            H = target.toCayleyGroup()
        else:
            H = target.toCayleyGroup() if hasattr(target, "toCayleyGroup") else target
        n = H.order()
        if n ** len(self.generators_names) > max_search:
            raise ValueError(__errorcolor__ + "Search space too large; raise max_search.")
        e = H._dict[H.identity()]
        inverse = [row.index(e) for row in H.cayley]
        relators = [self._cols(r) for r in self.relations]
        found = []
        for images in product(range(n), repeat=len(self.generators_names)):
            values = [v for h in images for v in (h, inverse[h])]
            for r in relators:
                x = e
                for c in r:
                    x = H.cayley[x][values[c]]
                if x != e:
                    break
            else:
                if surjective and len({e, *_subgroup_generated_by(H.cayley, images)}) != n:
                    continue
                found.append({g: H.elements[h] for g, h in zip(self.generators_names, images)})
        return found

    # ------------------------------ conversions -----------------------------

    def toCayleyGroup(self, max_elements=5000):
        if self.order() > max_elements:
            raise EnumerationError(__errorcolor__ + f"The group has {self.order()} elements; "
                                   "raise max_elements to build its Cayley table.")
        if self._cayley_cache is None:
            table, words, names = self._solve()
            n = len(table)
            position = {w: i for i, w in enumerate(words)}
            cayley = [[i] + [0] * (n - 1) for i in range(n)]
            for j in range(1, n):       # word j = shorter word + one letter
                previous, x = position[words[j][:-1]], words[j][-1]
                for i in range(n):
                    cayley[i][j] = table[cayley[i][previous]][x]
            self._cayley_cache = CayleyGroup(cayley, list(names), _skip_validation=True)
        return self._cayley_cache

    def toExplicitGroup(self):
        return self.toCayleyGroup().toExplicitGroup()

    def __getattr__(self, name):
        # Everything else (subgroups, is_abelian, cayley_graph...) comes from CayleyGroup
        if name.startswith("_") or not (name == "cayley" or hasattr(CayleyGroup, name)):
            raise AttributeError(name)
        return getattr(self.toCayleyGroup(), name)

    def __mul__(self, other):
        if isinstance(other, PresentedGroup):
            return self.direct_product(other)
        return direct_product(self.toCayleyGroup(), other)

    def __pow__(self, n):
        return direct_power(self.toCayleyGroup(), n)

    def __truediv__(self, subgroup):
        return self.toCayleyGroup().quotient(subgroup)

    # ---------------------------- representation ----------------------------

    def __str__(self):
        rels = ", ".join(r.compact() for r in self.relations)
        return f"〈 {', '.join(self.generators_names)} | {rels} 〉"

    def __repr__(self):
        return str(self)