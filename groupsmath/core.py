# ————————————————————————————————————————————————————————————— #
#                                                               #
#                          GroupsMath                           #
#        The educational Python library for Group Theory        #
#                                                               #
#                    by: Mario Sultan Romero                    #
#                                                               #
# ————————————————————————————————————————————————————————————— #


#################### IMPORTS ####################

import  matplotlib.pyplot   as      plt
import  matplotlib.colors   as      mcolors
import  numpy               as      np
from    abc                 import  abstractmethod, ABC
from    collections         import  Counter
from    itertools           import  permutations, combinations, product
from    math                import  gcd


#################### DEFINITIONS ####################

__version__ = "1.1.0"
__errorcolor__ = "\033[31m"

tgl_color = "#2A646E"
white = mcolors.LinearSegmentedColormap.from_list("white", ["white", "white"])
tgl = mcolors.LinearSegmentedColormap.from_list("tgl", ["white", tgl_color])
rainbow = mcolors.LinearSegmentedColormap.from_list("rainbow", ["#FF0000","#FF9100","#F2DA00","#2CDB00","#00DAE9","#1869FF"])#,"#7648FF","#D12BFF"])
rainbow8 = mcolors.LinearSegmentedColormap.from_list("rainbow8", ["#FF0000","#FF9100","#F2DA00","#2CDB00","#00DAE9","#1869FF","#7648FF","#FF1FF4"])

standard = ["#FF0000", "#1869FF", "#2CDB00", "#F2DA00", "#7648FF", "#FF9100", "#00DAE9", "#FF1FF4", "#000000", "#888888"]

def groupsmath_info():
    print("———————————————————————————————————————————————————————————————————————————")
    print("                                                                           ")
    print("                          > GroupsMath v"+__version__+"                              ")
    print("              The educational Python library for Group Theory              ")
    print("                                                                           ")
    print("GroupsMath is a Python module for constructing, studying, and manipulating ")
    print("finite groups. The project aims to provide a simple and intuitive interface")
    print("for working with finite groups and their algebraic properties.             ")
    print("                                                                           ")
    print("You can view all the information of the proyect in PyPI and GitHub:        ")
    print("· PyPI \033[36mhttps://pypi.org/project/GroupsMath/ \033[0m                               ")
    print("· GitHub \033[36mhttps://github.com/MarioSultan/GroupsMath \033[0m                        ")
    print("                                                                           ")
    print("The documentation of this library is in the following link:                ")
    print("· Documentation \033[36mhttps://groupsmath.readthedocs.io/en/latest/ \033[0m  ")
    print("                                                                           ")
    print("———————————————————————————————————————————————————————————————————————————")


#################### CLASSES ####################

class Group(ABC):
    @classmethod
    @abstractmethod
    def operation(self, a, b):
        pass

    @classmethod
    @abstractmethod
    def identity(self):
        pass

    @classmethod
    @abstractmethod
    def inverse(self, a):
        pass

class ExplicitGroup(Group):

    def __init__(self, elements, function, _skip_validation=False):

        if type(elements)!=list:
            raise ValueError(__errorcolor__+"The first argument of a ExplicitGroup instance must be a list")

        if not _skip_validation:
            valid, message = _check_explicit_group(elements,function)
            if not valid:
                raise ValueError(__errorcolor__+message)

        self.elements = elements
        self.function = function

    #–> DUNDERS 

    def __str__(self):
        return str(self._cayley())
    
    def __len__(self):
        return len(self.elements)
    
    def __contains__(self, element):
        return element in self.elements
    
    def __mul__(self, other):
        return direct_product(self.toCayleyGroup(),other.toCayleyGroup()).toExplicitGroup()
    
    def __pow__(self, n):
        return direct_power(self.toCayleyGroup(),n).toExplicitGroup()
    
    def __truediv__(self, subgroup):
        return self.quotient(subgroup)

    #–> TRANSFORMING METHODS 

    def toCayleyGroup(self):
        idx = {elem: i for i, elem in enumerate(self.elements)}
        cayley = [[idx[self.function(a, b)] for b in self.elements] for a in self.elements]
        return CayleyGroup(cayley, self.elements, _skip_validation=True)

    def _cayley(self):
        return [[self.function(a, b) for b in self.elements] for a in self.elements]

    #–> GROUP METHODS 
    
    def operation(self, a, b):
        return self.function(a,b)

    def identity(self):
        # In a group, the identity is the only element with e*e == e
        for e in self.elements:
            if self.function(e, e) == e:
                return e
        return None

    def inverse(self, a):
        e = self.identity()
        inv = None
        for i in self.elements:
            if self.operation(a,i)==e:
                inv = i
                break
        return inv

    #–> BASIC METHODS 

    def order(self):
        return len(self.elements)

    def element_orders(self):
        return self.toCayleyGroup().element_orders()

    def order_distribution(self):
        l = sorted(self.element_orders())
        return dict(Counter(l))

    def is_cyclic(self):
        return self.order() in self.element_orders()

    def center(self):
        Z = []
        for i in self.elements:
            r = True
            for j in self.elements:
                if self.function(i,j)!=self.function(j,i):
                    r = False
                    break
            if r:
                Z.append(i)
        return(Z)

    def is_abelian(self):
        return self.order()==len(self.center())

    def cayley_table(self, **kwargs):
        return self.toCayleyGroup().cayley_table(**kwargs)

    def cayley_graph(self, **kwargs):
        return self.toCayleyGroup().cayley_graph(**kwargs)

    #–> SUBGROUPS 

    def proper_subgroups(self):
        L = []
        for sub in self.toCayleyGroup().proper_subgroups():
            sub_grp = ExplicitGroup(sub.elements, self.function, _skip_validation=True)
            L.append(ExplicitSubgroup(sub_grp, self))
        return L

    def subgroups(self):
        # 1. Trivial subgroup {e}
        trivial_grp = ExplicitGroup([self.identity()], self.function, _skip_validation=True)
        trivial_subgroup = ExplicitSubgroup(trivial_grp, self)

        # 2. Proper subgroups
        subs = self.proper_subgroups()

        # 3. Total subgroup (the group G itself)
        total_subgroup = ExplicitSubgroup(self, self)

        return [trivial_subgroup] + subs + [total_subgroup]

    def normal_subgroups(self):
        return [sub for sub in self.subgroups() if sub.is_normal()]

    def is_simple(self):
        return self.toCayleyGroup().is_simple()

    def quotient(self, subgroup):
        if not isinstance(subgroup, ExplicitSubgroup):
            raise TypeError(__errorcolor__+"Argument must be an instance of ExplicitSubgroup")
        if subgroup.group is not self:
            raise ValueError(__errorcolor__+"The subgroup does not belong to this group")
        return subgroup.quotient()

    def centralizer(self, element):
        if element not in self.elements:
            raise ValueError(__errorcolor__ + f"Element '{element}' is not in group")
        
        cent = [g for g in self.elements if self.function(g, element) == self.function(element, g)]
        sub_grp = ExplicitGroup(cent, self.function, _skip_validation=True)
        return ExplicitSubgroup(sub_grp, self)

    def conjugacy_class(self, element):
        if element not in self.elements:
            raise ValueError(__errorcolor__ + f"Element '{element}' is not in group")
        
        c_class = set()
        for g in self.elements:
            g_inv = self.inverse(g)
            # g * element * g^-1
            conj = self.function(self.function(g, element), g_inv)
            c_class.add(conj)
        return list(c_class)

    def conjugacy_classes(self):
        return self.toCayleyGroup().conjugacy_classes()

    def commutator(self, a, b):
        if a not in self.elements or b not in self.elements:
            raise ValueError(__errorcolor__ + "Elements must belong to group")
        a_inv = self.inverse(a)
        b_inv = self.inverse(b)
        return self.function(self.function(self.function(a, b), a_inv), b_inv)

    def commutator_subgroup(self):
        elements = self.toCayleyGroup().commutator_subgroup().elements
        sub_grp = ExplicitGroup(elements, self.function, _skip_validation=True)
        return ExplicitSubgroup(sub_grp, self)

    def derived_subgroup(self, n=1):
        if n < 0:
            raise ValueError(__errorcolor__ + "n must be a non-negative integer")
        if n == 0:
            return ExplicitSubgroup(self, self)
        
        current = self.commutator_subgroup()
        for _ in range(n - 1):
            current = current.commutator_subgroup()
        return current

    def derived_series(self):
        series = [ExplicitSubgroup(self, self)]
        current = self.commutator_subgroup()
        series.append(current)
        
        while True:
            next_sub = current.commutator_subgroup()
            if len(next_sub) == len(current):
                break
            series.append(next_sub)
            current = next_sub
            
        return series

    def abelianization(self):
        return self.quotient(self.commutator_subgroup())

    def is_solvable(self):
        return len(self.derived_series()[-1]) == 1

    def hasse_diagram(self, **kwargs):
        return self.toCayleyGroup().hasse_diagram(**kwargs)
    
    #–> AUTOMORPHISMS 

    def is_automorphism(self, phi):
        return self.toCayleyGroup().is_automorphism(phi)

    def automorphisms(self):
        return self.toCayleyGroup().automorphisms()
    
    def automorphism_group(self):           # TO REVIEW (although it will probably stay like this)
        return self.toCayleyGroup().automorphism_group().toExplicitGroup()

    #–> GENERATORS 

    def generators(self):
        """Returns a set of generators of the whole group."""
        cayley_grp = self.toCayleyGroup()
        gen_indices = cayley_grp.generators()
        return [self.elements[i] for i in gen_indices]

    def generates(self, subset):
        """Checks whether a subset of elements generates the group."""
        if not all(e in self.elements for e in subset):
            raise ValueError(__errorcolor__ + "All elements in subset must belong to the group.")
            
        cayley_grp = self.toCayleyGroup()
        subset_indices = [self.elements.index(e) for e in subset]
        sub_indices = _subgroup_generated_by(cayley_grp.cayley, subset_indices)
        return len(sub_indices) == len(self)

    def rank(self):
        return len(self.generators())

    #-> ISOMORPHISMS

    def is_isomorphic_to(self, target):
        return self.toCayleyGroup().is_isomorphic_to(target)

class CayleyGroup(Group):

    def __init__(self, cayley, elements=None, _skip_validation=False):

        if not _skip_validation:
            valid, message = _check_cayley_group(cayley)
            if not valid:
                raise ValueError(__errorcolor__+message)

        if elements is None:
            elements = list(range(len(cayley)))

        if len(elements) != len(cayley):
            raise ValueError(__errorcolor__+"The number of elements must match the group order")

        self.cayley = cayley
        self.elements = elements
        self._dict = {elements[k]: k for k in range(len(elements))}

    #–> DUNDERS 

    def __str__(self):
        G = []
        for i in range(self.order()):
            g = []
            for j in range(self.order()):
                g.append(self.elements[self.cayley[i][j]])
            G.append(g)
        s = str(G)
        return f"{G}"

    def __len__(self):
        return self.order()

    def __contains__(self, element):
        return element in self.elements

    def __mul__(self, other):
        return direct_product(self,other)

    def __pow__(self, n):
        return direct_power(self,n)

    def __truediv__(self, subgroup):
        return self.quotient(subgroup)

    #–> TRANSFORMING METHODS 

    def toExplicitGroup(self):
        idx = {elem: i for i, elem in enumerate(self.elements)}
        def op(a, b):
            return self.elements[self.cayley[idx[a]][idx[b]]]
        return ExplicitGroup(list(self.elements), op, _skip_validation=True)
    
    #–> GROUP METHODS 

    def operation(self, a, b):
        try:
            return self.elements[self.cayley[self._dict[a]][self._dict[b]]]
        except KeyError:
            x = a if a not in self._dict else b
            raise ValueError(__errorcolor__+f"The value {x} is not an element of the group") from None

    def identity(self):
        # In a group, the identity is the only element with e*e == e
        for i, row in enumerate(self.cayley):
            if row[i] == i:
                return self.elements[i]
        return None

    def inverse(self, a):
        if a not in self._dict:
            raise ValueError(__errorcolor__+f"The value {a} is not an element of the group")
        e_idx = self._dict[self.identity()]
        return self.elements[self.cayley[self._dict[a]].index(e_idx)]

    #–> BASIC METHODS 

    def _print_group(self):
        print(f"CayleyGroup({self.cayley},{self.elements})")

    def order(self):
        return len(self.cayley)

    def element_orders(self):
        G = self.cayley
        O = [0] * len(G)
        for i in range(len(G)):
            if O[i]:
                continue
            # Walk the powers of i once and get the order of all of them
            powers = [i]
            while G[powers[-1]][i] != powers[-1] and len(powers) <= len(G):
                if G[powers[-1]][powers[-1]] == powers[-1]:
                    break
                powers.append(G[powers[-1]][i])
            m = len(powers)
            for k, p in enumerate(powers, start=1):
                O[p] = m // gcd(m, k)
        return O

    def order_distribution(self):
        l = sorted(self.element_orders())
        return dict(Counter(l))

    def is_cyclic(self):
        return self.order() in self.element_orders()

    def center(self):
        # An element is central if its row equals its column
        return [self.elements[i] for i, (row, col) in enumerate(zip(self.cayley, zip(*self.cayley))) if tuple(row) == col]

    def is_abelian(self):
        return self.order()==len(self.center())

    def cayley_table(self, title="", colormap=rainbow, names=None, math_mode=True):

        if names==None:
            if len(self.cayley)<=20:
                names=True
            else:
                names=False


        elements = range(len(self.cayley))
        fig, ax = plt.subplots(figsize=(6, 5))
        im = ax.imshow(self.cayley, cmap=colormap)
        ax.xaxis.tick_top()

        if math_mode:
            names_in_axis = [f"${i}$" for i in self.elements]
        else:
            names_in_axis = [f"{i}" for i in self.elements]

        if names:
            ax.set_xticks(np.arange(len(elements)))
            ax.set_yticks(np.arange(len(elements)))
            ax.set_xticklabels(names_in_axis)
            ax.set_yticklabels(names_in_axis)
        else:
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_xticklabels([])
            ax.set_yticklabels([])

        if names:
            if math_mode:
                for i in range(len(elements)):
                    for j in range(len(elements)):
                        color_texto = "black"
                        ax.text(
                            i,
                            j,
                            fr"${self.elements[self.cayley[j][i]]}$",
                            ha="center",
                            va="center",
                            color=color_texto,
                            fontsize=12,
                        )
            else:
                for i in range(len(elements)):
                                for j in range(len(elements)):
                                    color_texto = "black"
                                    ax.text(
                                        i,
                                        j,
                                        fr"{self.elements[self.cayley[j][i]]}",
                                        ha="center",
                                        va="center",
                                        color=color_texto,
                                        fontsize=12,
                                    )
        
        plt.title(title)
        plt.tight_layout()
        plt.show()

    def delete_names(self):
        self.elements = [i for i in range(len(self.elements))]
        self._dict = {i: i for i in self.elements}

    def cayley_graph(self, generators=None, title="", colormap=standard, names=None, edgenames=None, math_mode=True, node_size=1000):

        import networkx as nx

        if generators==None:
            generators = self.generators()
        else:
            if not self.generates(generators):
                raise ValueError(__errorcolor__+"The set provided does not generate the group.")

        if names==None:
            if len(self)<=20:
                names=True
            else:
                names=False

        if edgenames==None:
            if len(self)<=20:
                edgenames=True
            else:
                edgenames=False       

        gr = nx.DiGraph()

        if math_mode:
            for i in self.elements:
                gr.add_node("$"+str(i)+"$")
            for i in self.elements:
                for j in range(len(generators)):
                    gr.add_edge("$"+str(i)+"$","$"+str(self.operation(i,generators[j]))+"$",label=generators[j], color=colormap[j])
        else:
            for i in self.elements:
                gr.add_node(str(i))
            for i in self.elements:
                for j in range(len(generators)):
                    gr.add_edge(str(i),str(self.operation(i,generators[j])),label=generators[j], color=colormap[j])


        colors = [gr.edges[u, v]["color"]for u, v in gr.edges]

        if edgenames:
            edge_labels = nx.get_edge_attributes(gr, "label")
        else:
            edge_labels = []

        # Node positions: few crossings and as much symmetry as possible
        layout = _cayley_layout(self.cayley, [self._dict[g] for g in generators])
        pos = {node: layout[k] for k, node in enumerate(gr.nodes)}
        
        if names:
            nx.draw(gr,pos,with_labels=True, node_color="white", edgecolors="black", edge_color=colors, width=3, node_size=node_size)
            nx.draw_networkx_edge_labels(gr, pos, edge_labels=edge_labels)
        else:
            nx.draw(gr,pos,with_labels=False, node_color="black", edge_color=colors, width=3, node_size=250)

        plt.gca().set_aspect("equal", adjustable="datalim")    # Keep polygons regular
        plt.title(title)
        plt.show()

    #–> SUBGROUPS 

    def proper_subgroups(self):
        G = self.cayley
        E = self.elements
        n = len(G)
        e = self._dict[self.identity()]

        # 1. Cyclic subgroups (one generator for each)
        cyclic = {}
        for g in range(n):
            cyclic.setdefault(frozenset(_subgroup_generated_by(G, [g])), g)

        # 2. Every subgroup is a join of cyclic ones: extend until nothing new appears
        found = {H: [g] for H, g in cyclic.items()}
        queue = list(found)
        for H in queue:
            for g in cyclic.values():
                if g not in H:
                    gens = found[H] + [g]
                    K = frozenset(_subgroup_generated_by(G, gens))
                    if K not in found:
                        found[K] = gens
                        queue.append(K)

        # Sorted by order and then by elements
        subsets = sorted((sorted(H) for H in found if 1 < len(H) < n),
                         key=lambda H: (len(H), [x for x in H if x != e]))

        L = []
        for idxs in subsets:
            sub_names = [E[j] for j in idxs]
            sub_matrix = _reset_renaming(_subset(G, idxs))
            sub_grp = CayleyGroup(sub_matrix, sub_names, _skip_validation=True)
            L.append(CayleySubgroup(sub_grp, self))

        return L

    def subgroups(self):
        # 1. Trivial subgroup {e}
        trivial_grp = CayleyGroup([[0]], [self.identity()], _skip_validation=True)
        trivial_subgroup = CayleySubgroup(trivial_grp, self)

        # 2. Proper subgroups
        subs = self.proper_subgroups()

        # 3. Total subgroup (the group G itself)
        total_grp = CayleyGroup(self.cayley, self.elements, _skip_validation=True)
        total_subgroup = CayleySubgroup(total_grp, self)

        return [trivial_subgroup] + subs + [total_subgroup]

    def normal_subgroups(self):
        return [sub for sub in self.subgroups() if sub.is_normal()]

    def is_simple(self):
        # G is simple if the normal closure of every non-identity element is G
        n = self.order()
        e_name = self.identity()
        for c in self.conjugacy_classes():
            if c[0] == e_name:
                continue
            if len(_subgroup_generated_by(self.cayley, [self._dict[x] for x in c])) < n:
                return False
        return True

    def quotient(self, subgroup):
        if not isinstance(subgroup, CayleySubgroup):
            raise TypeError(__errorcolor__+"Argument must be an instance of CayleySubgroup")
        if subgroup.group is not self:
            raise ValueError(__errorcolor__+"The subgroup does not belong to this group")
        return subgroup.quotient()

    def centralizer(self, element):
        if element not in self.elements:
            raise ValueError(__errorcolor__ + f"Element '{element}' is not in group")
        
        a_idx = self._dict[element]
        cent_indices = [g_idx for g_idx in range(self.order()) if self.cayley[g_idx][a_idx] == self.cayley[a_idx][g_idx]]
        
        sub_names = [self.elements[i] for i in cent_indices]
        sub_matrix = _reset_renaming(_subset(self.cayley, cent_indices))
        sub_grp = CayleyGroup(sub_matrix, sub_names, _skip_validation=True)
        return CayleySubgroup(sub_grp, self)

    def conjugacy_class(self, element):
        if element not in self._dict:
            raise ValueError(__errorcolor__ + f"Element '{element}' is not in group")

        G = self.cayley
        a_idx = self._dict[element]
        e_idx = self._dict[self.identity()]
        c_class_indices = {G[G[g][a_idx]][G[g].index(e_idx)] for g in range(len(G))}
        return [self.elements[i] for i in c_class_indices]

    def conjugacy_classes(self):
        G = self.cayley
        e_idx = self._dict[self.identity()]
        inverses = [row.index(e_idx) for row in G]

        classes = []
        visited = set()
        for a in range(len(G)):
            if a not in visited:
                c = {G[G[g][a]][inverses[g]] for g in range(len(G))}
                classes.append([self.elements[i] for i in c])
                visited.update(c)
        return classes

    def commutator(self, a, b):
        return self.operation(self.operation(self.operation(a,b),self.inverse(a)),self.inverse(b))

    def commutator_subgroup(self):
        G = self.cayley
        e_idx = self._dict[self.identity()]
        inverses = [row.index(e_idx) for row in G]
        gen_indices = set()
        for a, row in enumerate(G):
            a_inv = inverses[a]
            for b, ab in enumerate(row):
                gen_indices.add(G[G[ab][a_inv]][inverses[b]])

        # Closure: multiplying by the commutators is enough
        gens = list(gen_indices)
        indices = list(gens)
        seen = set(indices)
        for x in indices:
            for y in gens:
                prod = G[x][y]
                if prod not in seen:
                    seen.add(prod)
                    indices.append(prod)

        sub_names = [self.elements[i] for i in indices]
        sub_matrix = _reset_renaming(_subset(G, indices))
        sub_grp = CayleyGroup(sub_matrix, sub_names, _skip_validation=True)
        return CayleySubgroup(sub_grp, self)

    def derived_subgroup(self, n=1):
        if n < 0:
            raise ValueError(__errorcolor__ + "n must be a non-negative integer")
        if n == 0:
            total_grp = CayleyGroup(self.cayley, self.elements, _skip_validation=True)
            return CayleySubgroup(total_grp, self)

        current = self.commutator_subgroup()
        for _ in range(n - 1):
            current = current.commutator_subgroup()
        return current

    def derived_series(self):
        total_grp = CayleyGroup(self.cayley, self.elements, _skip_validation=True)
        series = [CayleySubgroup(total_grp, self)]
        current = self.commutator_subgroup()
        series.append(current)

        while True:
            next_sub = current.commutator_subgroup()
            if len(next_sub) == len(current):
                break
            series.append(next_sub)
            current = next_sub

        return series

    def abelianization(self):
        return self.quotient(self.commutator_subgroup())

    def is_solvable(self):
        return len(self.derived_series()[-1]) == 1

    def hasse_diagram(self, **kwargs):
        from groupsmath.hasse import draw_hasse
        return draw_hasse(self, **kwargs)

    #–> AUTOMORPHISMS 

    def is_automorphism(self, phi):

        if not isinstance(phi, (tuple, list)):
            return False

        n = self.order()
        if len(phi) != n:
            return False

        # 1. Bijectivity (must be a full permutation of the indices 0..n-1)
        if set(phi) != set(range(n)):
            return False

        # 2. The identity is preserved
        e_idx = self._dict[self.identity()]
        if phi[e_idx] != e_idx:
            return False

        # 3. The operation is preserved: phi(a * b) == phi(a) * phi(b)
        G = self.cayley
        image = phi.__getitem__
        for i, row in enumerate(G):
            if list(map(image, row)) != list(map(G[phi[i]].__getitem__, phi)):
                return False

        return True

    def automorphisms(self):
        """Computes Aut(G): searches only for a few generators of Aut(G) and composes them."""
        n = self.order()
        G = self.cayley
        e_idx = self._dict[self.identity()]
        gens_idx = [self._dict[g] for g in self.generators()]
        r = len(gens_idx)

        # Invariants preserved by any automorphism: order, size of the
        # conjugacy class and number of square roots
        orders = self.element_orders()
        class_size = [0] * n
        for c in self.conjugacy_classes():
            for x in c:
                class_size[self._dict[x]] = len(c)
        roots = Counter(G[x][x] for x in range(n))
        invariant = [(orders[x], class_size[x], roots[x]) for x in range(n)]
        candidates = [[h for h in range(n) if invariant[h] == invariant[g]] for g in gens_idx]

        def extend(images):
            # Extends g_i -> images[i] to the subgroup generated by those g_i
            phi = [None] * n
            phi[e_idx] = e_idx
            used = {e_idx}
            queue = [e_idx]
            pairs = list(zip(gens_idx, images))
            for curr in queue:
                row = G[curr]
                image_row = G[phi[curr]]
                for g, h in pairs:
                    x = row[g]
                    y = image_row[h]
                    if phi[x] is None:
                        if y in used:       # Not injective
                            return None
                        phi[x] = y
                        used.add(y)
                        queue.append(x)
                    elif phi[x] != y:       # Not a homomorphism
                        return None
            return phi

        def search(images):
            # Depth-first search of one automorphism, discarding bad branches early
            phi = extend(images)
            if phi is None:
                return None
            if len(images) == r:
                return tuple(phi)
            for h in candidates[len(images)]:
                found = search(images + [h])
                if found:
                    return found
            return None

        def orbit(point, perms):
            reached = {point}
            queue = [point]
            for x in queue:
                for p in perms:
                    if p[x] not in reached:
                        reached.add(p[x])
                        queue.append(p[x])
            return reached

        # 1. Generators of Aut(G), level by level: automorphisms fixing g_1..g_(i-1)
        aut_gens = []
        for i in reversed(range(r)):
            reached = orbit(gens_idx[i], aut_gens)
            failed = set()
            for h in candidates[i]:
                if h not in reached and h not in failed:
                    phi = search(gens_idx[:i] + [h])
                    if phi:
                        aut_gens.append(phi)
                        reached = orbit(gens_idx[i], aut_gens)
                    else:
                        failed |= orbit(h, aut_gens)

        # 2. Aut(G) is the closure of its generators under composition
        auts = [tuple(range(n))]
        seen = set(auts)
        for a in auts:
            for p in aut_gens:
                b = tuple(map(p.__getitem__, a))
                if b not in seen:
                    seen.add(b)
                    auts.append(b)

        # Sorted by the images of the generators of G
        auts.sort(key=lambda a: [a[g] for g in gens_idx])

        # These are automorphisms by construction: no need to validate them again
        valid_auts = []
        for phi in auts:
            aut = Automorphism.__new__(Automorphism)
            aut.phi = phi
            aut.group = self
            valid_auts.append(aut)

        return valid_auts
    
    def automorphism_group(self):
        auts = [i.phi for i in self.automorphisms()]
        n = len(auts)
        dict_auts = {a: i for i, a in enumerate(auts)}
        identity_idx = dict_auts[tuple(range(self.order()))]

        # Cayley table of Aut(G): (a o b)[x] = a[b[x]]
        # Only the rows of a few generators are computed by composing permutations.
        # By associativity, row(s o a)[b] = row(s)[row(a)[b]], which gives the rest.
        cayley_aut = [None] * n
        cayley_aut[identity_idx] = list(range(n))
        reached = [identity_idx]
        gen_rows = []

        for i, s in enumerate(auts):
            if cayley_aut[i] is not None:
                continue
            gen_rows.append([dict_auts[tuple(map(s.__getitem__, b))] for b in auts])
            for a in reached:
                for row_s in gen_rows:
                    c = row_s[a]
                    if cayley_aut[c] is None:
                        cayley_aut[c] = list(map(row_s.__getitem__, cayley_aut[a]))
                        reached.append(c)

        names_aut = [str(a) for a in auts]
        return CayleyGroup(cayley_aut, names_aut, _skip_validation=True)

    #–> GENERATORS 

    def generators(self):
        """Returns a list with the elements of a minimal generating set."""
        n = self.order()
        current_subgroup = {self._dict[self.identity()]}
        generators_indices = []

        while len(current_subgroup) < n:
            # Find the element outside the current subgroup that maximizes the closure
            best_candidate = None
            best_closure = current_subgroup
            # Elements inside an already computed closure cannot give a larger one
            covered = set(current_subgroup)

            for candidate in range(n):
                if candidate not in covered:
                    closure = set(_subgroup_generated_by(self.cayley, generators_indices + [candidate]))
                    covered |= closure

                    if len(closure) > len(best_closure):
                        best_closure = closure
                        best_candidate = candidate

                    # Stop early if the whole group is reached
                    if len(closure) == n:
                        generators_indices.append(candidate)
                        return [self.elements[i] for i in generators_indices]

            generators_indices.append(best_candidate)
            current_subgroup = best_closure

        return [self.elements[i] for i in generators_indices]

    def generates(self, subset):
        """Checks whether a subset of elements generates the group."""
        if not all(e in self.elements for e in subset):
            raise ValueError(__errorcolor__ + "All elements in subset must belong to the group.")
            
        subset_indices = [self._dict[e] for e in subset]
        sub_indices = _subgroup_generated_by(self.cayley, subset_indices)
        return len(sub_indices) == self.order()

    def rank(self):
        return len(self.generators())

    #-> ISOMORPHISMS

    def is_isomorphic_to(self, target):
        """Checks whether this group is isomorphic to the group 'target'."""
        # Convert to CayleyGroup if an ExplicitGroup is given
        if hasattr(target, "toCayleyGroup"):
            H = target.toCayleyGroup()
        else:
            H = target

        G = self

        # --- PHASE 1: Algebraic invariant filters ---
        if G.order() != H.order():
            return False

        if G.is_abelian() != H.is_abelian():
            return False

        orders_G = G.element_orders()
        orders_H = H.element_orders()
        if Counter(orders_G) != Counter(orders_H):
            return False

        if len(G.center()) != len(H.center()):
            return False

        # --- PHASE 2: Isomorphism search through generators ---
        n = G.order()

        # 1. Generators of G (as indices)
        e_idx_G = G._dict[G.identity()]
        e_idx_H = H._dict[H.identity()]
        gens_G_idx = [G._dict[g] for g in G.generators()]

        # 2. Candidates in H for each generator of G (same order required)
        candidates_per_gen = [
            [h for h, o in enumerate(orders_H) if o == orders_G[g]]
            for g in gens_G_idx
        ]

        # 3. Try generator assignments
        for tuple_h_indices in product(*candidates_per_gen):
            mapping = {e_idx_G: e_idx_H}
            used = {e_idx_H}
            queue = [e_idx_G]
            valid = True
            pairs = list(zip(gens_G_idx, tuple_h_indices))

            # Extend the map to the whole group by multiplying by generators.
            # Checking every (element, generator) pair proves it is a homomorphism.
            for curr in queue:
                row = G.cayley[curr]
                image_row = H.cayley[mapping[curr]]
                for g, h in pairs:
                    next_g = row[g]
                    expected_h = image_row[h]

                    if next_g in mapping:
                        if mapping[next_g] != expected_h:
                            valid = False
                            break
                    elif expected_h in used:
                        valid = False
                        break
                    else:
                        mapping[next_g] = expected_h
                        used.add(expected_h)
                        queue.append(next_g)
                if not valid:
                    break

            if valid and len(mapping) == n:
                return True

        return False

class Subgroup(ABC):
    pass

class ExplicitSubgroup(ExplicitGroup, Subgroup):

    def __init__(self, subgroup: ExplicitGroup, group: ExplicitGroup):
        if not isinstance(subgroup, ExplicitGroup) or not isinstance(group, ExplicitGroup):
            raise ValueError(__errorcolor__+"Both arguments must be instances of ExplicitGroup")

        idx = {name: i for i, name in enumerate(group.elements)}
        try:
            subgroup_indices = [idx[name] for name in subgroup.elements]
        except KeyError:
            raise ValueError(__errorcolor__+"All elements of subgroup must belong to group")

        self.subgroup = subgroup
        self.group = group
        self.gelements = group.elements
        self._indices = subgroup_indices

        super().__init__(subgroup.elements, group.function, _skip_validation=True)

    #–> DUNDERS 

    def __truediv__(self, other):
        return self.quotient()

    def __le__(self, group):
        return group == self.group

    def __lt__(self, group):
        return group == self.group and self.subgroup.order() < self.group.order()

    #-> GRAPHS

    def cayley_table(self, **kwargs):
        return self.subgroup.cayley_table(**kwargs)

    def cayley_graph(self, **kwargs):
        return self.subgroup.cayley_graph(**kwargs)

    def hasse_diagram(self, **kwargs):
        return self.subgroup.hasse_diagram(**kwargs)

    #–> QUOTIENTS & COSETS

    def coset(self, element, side="left", return_names=True):
        if side not in ("left", "right"):
            raise ValueError(__errorcolor__+"side must be either 'left' or 'right'")

        try:
            elem_idx = self.gelements.index(element)
        except ValueError:
            raise ValueError(__errorcolor__+f"Element '{element}' is not present in parent group elements.")

        coset_indices = []
        for h_idx in self._indices:
            h = self.gelements[h_idx]
            ah = self.function(element, h) if side == "left" else self.function(h, element)
            ah_idx = self.gelements.index(ah)
            if ah_idx not in coset_indices:
                coset_indices.append(ah_idx)

        coset_indices.sort()

        if return_names:
            return [self.gelements[i] for i in coset_indices]
        return coset_indices

    def is_normal(self):
        f = self.function
        H = self.elements
        return all({f(g, h) for h in H} == {f(h, g) for h in H} for g in self.gelements)

    def quotient(self):
        """Computes the quotient group G/H, returning an ExplicitGroup instance."""
        if not self.is_normal():
            raise ValueError(__errorcolor__+"The subgroup must be normal to construct a quotient group.")

        # 1. Cosets, and the coset index of each element of G
        idx = {name: i for i, name in enumerate(self.gelements)}
        cosets = []
        elem_to_coset = {}
        for name in self.gelements:
            if name not in elem_to_coset:
                members = sorted({idx[self.function(name, h)] for h in self.elements})
                c = [self.gelements[i] for i in members]
                for x in c:
                    elem_to_coset[x] = len(cosets)
                cosets.append(c)

        # 2. Names with the same format as CayleyGroup ("{e,r}")
        quotient_names = [f"{{{','.join(str(e) for e in c)}}}" for c in cosets]

        # 3. Operation of the ExplicitGroup, working with strings
        name_to_idx = {name: i for i, name in enumerate(quotient_names)}

        def quotient_op(coset_name_a, coset_name_b):
            rep1 = cosets[name_to_idx[coset_name_a]][0]
            rep2 = cosets[name_to_idx[coset_name_b]][0]
            return quotient_names[elem_to_coset[self.function(rep1, rep2)]]

        return ExplicitGroup(quotient_names, quotient_op, _skip_validation=True)

class CayleySubgroup(CayleyGroup, Subgroup):

    def __init__(self, subgroup:CayleyGroup, group:CayleyGroup):

        if not isinstance(subgroup, CayleyGroup) or not isinstance(group, CayleyGroup):
            raise ValueError(__errorcolor__+"Both arguments must be instances of CayleyGroup")

        try:
            subgroup_indices = [group._dict[name] for name in subgroup.elements]
        except KeyError:
            raise ValueError(__errorcolor__+"All elements of subgroup must belong to group")

        if not _form_subgroup(group.cayley, subgroup_indices):
            raise ValueError(__errorcolor__+"The provided group is not a valid subgroup of the main group")

        # Everything that works on groups also works on subgroups.
        # The table was already validated when `subgroup` was built.
        super().__init__(subgroup.cayley, subgroup.elements, _skip_validation=True)

        self.subgroup = subgroup
        self.group = group
        self.cayley = subgroup.cayley
        self.elements = subgroup.elements
        self.gcayley = group.cayley
        self.gelements = group.elements
        self._indices = subgroup_indices

    #–> DUNDERS 

    def __truediv__(self, other):
        """Allows the natural syntax G / H or H / H."""
        return self.quotient()

    def __le__(self, group):
        return group==self.group

    def __lt__(self, group):
        return group==self.group and self.subgroup.order()<self.group.order()

    def _isin(self, subgroup):
        if not isinstance(subgroup, CayleySubgroup):
            return False

        return set(self._indices).issubset(set(subgroup._indices))

    def _is_covered(self, other):
        if not self._isin(other):
            return False

        low, high = set(self._indices), set(other._indices)
        if low == high:
            return False

        # There is an intermediate subgroup iff some <self, g> is smaller than other
        checked = set(low)
        for g in high - low:
            if g not in checked:
                K = _subgroup_generated_by(other.group.cayley, self._indices + [g])
                if len(K) < len(high):
                    return False
                checked.add(g)

        return True

    #-> GRAPHS

    def cayley_table(self, **kwargs):
        return self.subgroup.cayley_table(**kwargs)

    def cayley_graph(self, **kwargs):
        return self.subgroup.cayley_graph(**kwargs)

    def hasse_diagram(self, **kwargs):
        return self.subgroup.hasse_diagram(**kwargs)

    #–> QUOTIENTS 

    def coset(self, element, side="left", return_names=True):
        if side not in ("left", "right"):
            raise ValueError(__errorcolor__+"side must be either 'left' or 'right'")

        try:
            elem_idx = self.group._dict[element]
        except KeyError:
            raise ValueError(__errorcolor__+f"Element '{element}' is not present in parent group names.")

        G = self.gcayley
        if side == "left":
            row = G[elem_idx]
            coset_indices = sorted({row[h] for h in self._indices})
        else:
            coset_indices = sorted({G[h][elem_idx] for h in self._indices})

        if return_names:
            return [self.gelements[i] for i in coset_indices]
        return coset_indices

    def is_normal(self):
        G = self.gcayley
        H = self._indices
        return all({row[h] for h in H} == {G[h][g] for h in H} for g, row in enumerate(G))

    def quotient(self):
        """Computes the quotient group G/H, returning a CayleyGroup instance."""
        if not self.is_normal():
            raise ValueError(__errorcolor__+"The subgroup must be normal to construct a quotient group.")

        # 1. Cosets (as indices), and the coset index of each element of G
        G = self.gcayley
        cosets = []
        elem_to_coset = [None] * len(G)
        for g, row in enumerate(G):
            if elem_to_coset[g] is None:
                c = sorted({row[h] for h in self._indices})
                for x in c:
                    elem_to_coset[x] = len(cosets)
                cosets.append(c)

        # 2. Cayley table of the quotient, using one representative per coset
        reps = [c[0] for c in cosets]
        quotient_cayley = [[elem_to_coset[G[a][b]] for b in reps] for a in reps]

        # 3. Coset names, e.g. "{e,r}"
        quotient_names = [f"{{{','.join(str(self.gelements[i]) for i in c)}}}" for c in cosets]

        return CayleyGroup(quotient_cayley, quotient_names, _skip_validation=True)

class Element:

    def __init__(self, element, group):

        if not isinstance(group, Group):
            raise TypeError(__errorcolor__+"Argument must be an instance of Group")

        if element not in group:
            raise ValueError(__errorcolor__+"The element must belong to the group.")

        self.element = element
        self.group = group

        # Safe index handling depending on the kind of group
        if hasattr(group, "elements") and isinstance(group.elements, list):
            self.index = group.elements.index(element)
        else:
            self.index = None

    #–> DUNDERS 

    def __str__(self):
        return str(self.element)

    def __mul__(self, other):
        if self.group != other.group:
            raise ValueError(__errorcolor__+"Elements belong to different groups.")
        return Element(self.group.operation(self.element, other.element), self.group)

    def __pow__(self, k: int):
        if not isinstance(k, int):
            raise ValueError(__errorcolor__+"n must be an integer")
        if k == 0:
            return Element(self.group.identity(), self.group)

        base = (self if k > 0 else self.inverse()).element
        k = abs(k)
        op = self.group.operation
        result = None
        # Exponentiation by squaring
        while k:
            if k & 1:
                result = base if result is None else op(result, base)
            k >>= 1
            if k:
                base = op(base, base)
        return Element(result, self.group)

    def __eq__(self, other):
        if not isinstance(other, Element):
            return False
        if isinstance(self.element, np.ndarray) or isinstance(other.element, np.ndarray):
            return np.allclose(self.element, other.element) and self.group == other.group
        return self.element == other.element and self.group == other.group

    #–> OTHER FUNCTIONS 

    def inverse(self):
        inv = self.group.inverse(self.element)
        return Element(inv, self.group)

    def order(self):
        e = self.group.identity()
        p = self.element
        o = 1
        while p != e:
            p = self.group.operation(p, self.element)
            o += 1
        return o

class Automorphism:

    def __init__(self,phi:tuple,group:CayleyGroup):

        if not group.is_automorphism(phi):
            raise ValueError(__errorcolor__+"The tuple phi has to be an automorphism of G.")

        self.phi = phi
        self.group = group

    def __len__(self):
        return len(self.phi)

    def __str__(self):
        return str(self.phi)

class AutomorphismFunction:

    def __init__(self,function:list,group:CayleyGroup):
        f = []
        for i in function:
            if type(i)==Automorphism:
                f.append(i.phi)
            elif type(i)==tuple:
                if not group.is_automorphism(i):
                    raise ValueError(__errorcolor__+"The transformation is not a valid automorfism for this group.")
                f.append(i)
            else:
                raise TypeError(__errorcolor__+"The argument must be a list of a Automorphisms or tuples.")
            
        self.phi = f
        self.group = group

    def __str__(self):
        return str(self.phi)


#################### HIDDEN FUNCTIONS ####################

def _is_closed(tabla):
    n = len(tabla)
    E = _get_elements(tabla)
    if len(E)!=n:
        return False
    for fila in tabla:
        if len(fila) != n:
            return False
    return True

def _check_cayley_group(tabla):
    n = len(tabla)

    # 1. Closure
    for fila in tabla:
        if len(fila) != n:
            return (False,"ClosingError")
        for x in fila:
            if not (0 <= x < n):
                return (False,"ClosingError")

    # 2. Every row and column must be a permutation
    conjunto = set(range(n))

    for i, fila in enumerate(tabla):
        if set(fila) != conjunto:
            return (False,f"UniquenessError – row {i}")

    for j, columna in enumerate(zip(*tabla)):
        if set(columna) != conjunto:
            return (False,f"UniquenessError – column {j}")

    # 3. Find the identity
    identidad = list(range(n))
    neutro = None

    for e in range(n):
        if list(tabla[e]) == identidad and all(tabla[a][e] == a for a in range(n)):
            neutro = e
            break

    if neutro is None:
        return (False,"IndentityError – no identity element found")

    # 4. Inverses
    for a in range(n):
        b = list(tabla[a]).index(neutro)
        if tabla[b][a] != neutro:
            return (False,f"InverseError – ({a},{n-1})")

    # 5. Associativity (vectorized: one n x n comparison for each a)
    T = np.asarray(tabla)
    for a in range(n):
        distintos = T[T[a]] != T[a][T]
        if distintos.any():
            b, c = np.argwhere(distintos)[0]
            return (False,f"AssociativityError – ({a},{b},{c})")

    return (True,"G is a group")

def _check_explicit_group(elements: list, operation) -> tuple[bool, str]:
    n = len(elements)
    if n == 0:
        return False, "EmptySetError – Group cannot be empty"

    # Fast element -> index map in O(1) to avoid .index()
    elem_to_idx = {elem: i for i, elem in enumerate(elements)}
    
    if len(elem_to_idx) != n:
        return False, "DuplicateElementError – Elements must be unique"

    # 1. CLOSURE AND FAST TABULATION O(n²)
    # Results are stored as indices to speed up the associativity check
    cayley_indices = [[0] * n for _ in range(n)]
    
    for i in range(n):
        a = elements[i]
        for j in range(n):
            res = operation(a, elements[j])
            if res not in elem_to_idx:
                return False, f"ClosureError – Result of operation({a}, {elements[j]}) is not in group"
            cayley_indices[i][j] = elem_to_idx[res]

    # 2. IDENTITY ELEMENT O(n)
    identity_idx = None
    for e_idx in range(n):
        is_identity = True
        for a_idx in range(n):
            # e * a == a and a * e == a
            if cayley_indices[e_idx][a_idx] != a_idx or cayley_indices[a_idx][e_idx] != a_idx:
                is_identity = False
                break
        if is_identity:
            identity_idx = e_idx
            break

    if identity_idx is None:
        return False, "IdentityError – No neutral element found"

    # 3. INVERSE ELEMENTS O(n²)
    for a_idx in range(n):
        has_inverse = False
        for b_idx in range(n):
            if cayley_indices[a_idx][b_idx] == identity_idx and cayley_indices[b_idx][a_idx] == identity_idx:
                has_inverse = True
                break
        if not has_inverse:
            return False, f"InverseError – Element '{elements[a_idx]}' has no inverse"

    # 4. ASSOCIATIVITY O(n³), vectorized
    # Checked last because it is the most expensive step.
    T = np.array(cayley_indices)
    for a in range(n):
        mismatch = T[T[a]] != T[a][T]
        if mismatch.any():
            b, c = np.argwhere(mismatch)[0]
            return False, f"AssociativityError – Failed for elements ({elements[a]}, {elements[b]}, {elements[c]})"

    return True, "Valid Group"

def _subset(G, elements):
    return [[row[c] for c in elements] for row in (G[r] for r in elements)]

def _form_subgroup(G,elements):
    # By the properties of subgroups, only closure must be checked; the rest is inherited from the main group.
    return _is_closed(_reset_renaming(_subset(G,elements)))

def _sign(p):
    """
    Returns:
        1  -> even permutation
       -1  -> odd permutation
    """
    inv = 0
    n = len(p)

    for i in range(n):
        for j in range(i+1, n):
            if p[i] > p[j]:
                inv += 1

    return 1 if inv % 2 == 0 else -1

def _renamed_elements(G,L):
    return [[L[i] for i in I] for I in G]

def _get_elements(G):
    """
    Returns a list with all the unique elements/names that appear
    in the Cayley table G, keeping the order of first appearance.
    
    Parameters:
        G: List of lists representing the Cayley table.
        
    Returns:
        List with the unique elements of the group.
    """
    # dict.fromkeys() removes duplicates preserving the order of appearance
    return list(dict.fromkeys(e for fila in G for e in fila))

def _min_div(n):
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return i
    return n

def _cayley_layout(cayley, gens):
    """
    Positions for the nodes of a Cayley graph. Several symmetric drawings are
    built and the most readable one (fewest crossings and overlaps) is returned.
    """
    import networkx as nx

    n = len(cayley)
    if n == 1:
        return np.zeros((1, 2))

    edges = sorted({tuple(sorted((x, cayley[x][g]))) for x in range(n) for g in gens if cayley[x][g] != x})
    graph = nx.Graph(edges)
    graph.add_nodes_from(range(n))
    E = np.array(edges)

    def polygon(k, radius=1.0, phase=0.0):
        angles = np.pi/2 + phase - 2*np.pi*np.arange(k)/k
        return radius*np.column_stack((np.cos(angles), np.sin(angles)))

    def cycles(g):
        # Cycles of the right multiplication by g (left cosets of <g>)
        seen, result = set(), []
        for x in range(n):
            if x not in seen:
                cycle = [x]
                while cayley[cycle[-1]][g] != x:
                    cycle.append(cayley[cycle[-1]][g])
                seen.update(cycle)
                result.append(cycle)
        return result

    def coset_layouts(g):
        blocks = cycles(g)
        m, k = len(blocks[0]), len(blocks)
        block_of = {x: i for i, block in enumerate(blocks) for x in block}

        # Order the cosets by proximity, remembering the edge used to reach each one
        order, parent = [0], {}
        for i in order:
            for x in blocks[i]:
                for h in gens:
                    j = block_of[cayley[x][h]]
                    if j != 0 and j not in parent:
                        parent[j] = (x, cayley[x][h])
                        order.append(j)

        # 1. Concentric polygons, turned so that the connecting edges are radial
        for direction in (1, -1):
            for twist in (0.0, np.pi/m):
                P = np.zeros((n, 2))
                angle = {}
                for level, i in enumerate(order):
                    block = blocks[i]
                    if level == 0:
                        start, step, base = 0, 1, 0.0
                    else:
                        x, y = parent[i]
                        start, base = block.index(y), angle[x] + twist
                        step = direction
                    radius = 1.0 - 0.7*level/max(k - 1, 1)
                    for t in range(m):
                        v = block[(start + step*t) % m]
                        angle[v] = base + 2*np.pi*t/m
                        P[v] = radius*np.array((np.sin(angle[v]), np.cos(angle[v])))
                yield P

        # 2. Small polygons placed around a circle
        if k > 2 and m > 1:
            centers = polygon(k)
            small = 0.8*np.sin(np.pi/k) if m > 2 else 0.5*np.sin(np.pi/k)
            position = {i: level for level, i in enumerate(order)}
            for direction in (1, -1):
                P = np.zeros((n, 2))
                for i, block in enumerate(blocks):
                    corners = polygon(m, small)
                    block = block[::direction]
                    # Rotate the polygon so that its vertices face their neighbours
                    def cost(shift):
                        total = 0.0
                        for t, x in enumerate(block):
                            here = centers[position[i]] + corners[(t + shift) % m]
                            for h in gens:
                                j = block_of[cayley[x][h]]
                                if j != i:
                                    total += np.linalg.norm(here - centers[position[j]])
                        return total
                    shift = min(range(m), key=cost)
                    for t, x in enumerate(block):
                        P[x] = centers[position[i]] + corners[(t + shift) % m]
                yield P

    def planar_layouts():
        # Tutte embedding: crossing-free drawing of planar graphs, seen "through a face"
        planar, embedding = nx.check_planarity(graph)
        if not planar or n < 4 or not nx.is_biconnected(graph):
            return
        seen, faces = set(), []
        for u, v in list(embedding.edges()):
            if (u, v) not in seen:
                faces.append(embedding.traverse_face(u, v, mark_half_edges=seen))
        by_size = {}
        for face in faces:
            if len(set(face)) == len(face) > 2:
                by_size.setdefault(len(face), face)
        for size in sorted(by_size, reverse=True)[:3]:
            face = by_size[size]
            fixed = np.zeros((n, 2))
            fixed[face] = polygon(size, phase=np.pi/size)
            A = np.eye(n)
            for v in range(n):
                if v not in face:
                    neighbours = list(graph[v])
                    A[v, neighbours] = -1.0/len(neighbours)
            P = np.linalg.solve(A, fixed)
            dist = np.linalg.norm(P[:, None] - P[None], axis=2)
            if dist[dist > 0].min() < (0.3 if n <= 20 else 0.15):
                # Spread out the crowded center
                radius = np.linalg.norm(P, axis=1, keepdims=True)
                P = P*np.maximum(radius, 1e-9)**-0.4
            yield P

    def stress_layout():
        # Stress majorization: drawn distances follow the distances in the graph
        D = np.full((n, n), float(n))
        for u, lengths in nx.all_pairs_shortest_path_length(graph):
            D[u, list(lengths)] = list(lengths.values())
        W = 1.0/(D + np.eye(n))**2
        np.fill_diagonal(W, 0.0)
        inverse = np.linalg.pinv(np.diag(W.sum(axis=1)) - W)
        P = np.random.default_rng(0).random((n, 2))
        for _ in range(200):
            dist = np.linalg.norm(P[:, None] - P[None], axis=2)
            B = -W*D/np.where(dist > 1e-9, dist, np.inf)
            np.fill_diagonal(B, 0.0)
            np.fill_diagonal(B, -B.sum(axis=1))
            P = inverse @ B @ P
        return P

    def normalize(P):
        P = P - P.mean(axis=0)
        return P/max(np.abs(P).max(), 1e-9)

    def penalty(P):
        a, b = P[E[:, 0]], P[E[:, 1]]
        d = b - a

        def side(points):
            rel = points[None] - a[:, None]
            return d[:, None, 0]*rel[..., 1] - d[:, None, 1]*rel[..., 0]

        sa, sb = side(a), side(b)
        split = (sa*sb < -1e-12)
        crossings = np.count_nonzero(split & split.T)//2

        # Nodes lying on (or very near) edges that are not theirs
        radius = 0.11 if n <= 20 else 0.055     # Approximate size of a drawn node
        rel = P[None] - a[:, None]
        t = np.clip((rel*d[:, None]).sum(axis=2)/np.maximum((d*d).sum(axis=1), 1e-12)[:, None], 0, 1)
        gap = np.linalg.norm(rel - t[..., None]*d[:, None], axis=2)
        gap[np.arange(len(E)), E[:, 0]] = np.inf
        gap[np.arange(len(E)), E[:, 1]] = np.inf
        hidden = np.clip(1 - gap/(1.5*radius), 0, None).sum()

        dist = np.linalg.norm(P[:, None] - P[None], axis=2)
        np.fill_diagonal(dist, np.inf)
        crowded = np.clip(1 - dist.min(axis=1)/(3.15*radius), 0, None).sum()

        lengths = np.linalg.norm(d, axis=1)
        unevenness = lengths.std()/max(lengths.mean(), 1e-9)

        return 4*crossings + 12*hidden + 18*crowded + 2*unevenness - 6*symmetry(P)

    def symmetry(P):
        # Average fraction of nodes preserved by some rotations and a mirror image
        maps = [np.array(((np.cos(t), -np.sin(t)), (np.sin(t), np.cos(t))))
                for t in (2*np.pi/k for k in (2, 3, 4, 5, 6))]
        maps.append(np.diag((-1.0, 1.0)))
        scores = [(np.linalg.norm((P @ M.T)[:, None] - P[None], axis=2).min(axis=1) < 0.03).mean() for M in maps]
        return sum(sorted(scores)[-3:])/3

    if len(gens) == 1 and len(cycles(gens[0])) == 1:
        return polygon(n)[np.argsort(cycles(gens[0])[0])]

    if n > 200:     # Too large to compare drawings
        return normalize(stress_layout())

    candidates = [P for g in gens for P in coset_layouts(g)]
    candidates += list(planar_layouts())
    scored = [(penalty(P), P) for P in map(normalize, candidates)]
    # The force-like drawing is irregular: it must be clearly better to be chosen
    stress = normalize(stress_layout())
    scored.append((penalty(stress) + 15, stress))
    return min(scored, key=lambda item: item[0])[1]

def _graded_power_set_with_id(orders):

    # Setup
    n = len(orders)
    m = _min_div(n)
    e = orders.index(1)

    # Possible subgroup orders (Lagrange)
    R = []
    for r in range(int(n/m)):
        if n%(r+1)==0:
            R.append(r+1)
    #R.append(n)

    Rm = []
    for r in R[1:]:
        Rm.append(r-1)

    P = []

    # Main loop
    for rm in Rm:
        E = []
        for el in range(1,n):
            if (rm+1)%orders[el]==0:
                E.append(el)

        for c in list(combinations(E, rm)):
            P.append(sorted([e]+list(c)))

    return P

def _is_closed_subset(G_cayley, indices):
    """Checks closure in O(|H|^2) using a set of indices."""
    indices_set = set(indices)
    return all(indices_set.issuperset(map(G_cayley[i].__getitem__, indices)) for i in indices)

def _operate_cosets(G,C,A,B):
    a = A[0]
    b = B[0]
    g = G[a][b]
    for i in C:
        if g in i:
            r = i
            break
    return r

def _subgroup_generated_by(cayley, generators_indices):

    generated = set(generators_indices)
    queue = list(generators_indices)

    # In a finite group, right multiplication by the generators is enough
    for current in queue:
        row = cayley[current]
        for g in generators_indices:
            prod = row[g]
            if prod not in generated:
                generated.add(prod)
                queue.append(prod)

    return sorted(generated)


#################### PRODUCTS ####################

def direct_product(A:CayleyGroup,B:CayleyGroup):
    m = B.order()

    G = [[a * m + b for a in row_a for b in row_b]
         for row_a in A.cayley for row_b in B.cayley]

    names_B = [str(b) for b in B.elements]
    names = [a + "," + b for a in map(str, A.elements) for b in names_B]

    return CayleyGroup(G,names,_skip_validation=True)

def direct_power(G:CayleyGroup,n):
    if n==0:
        return CayleyGroup([[0]],"e")
    elif n==1:
        return G
    elif n>=2:
        H = G
        for i in range(n-1):
            H = direct_product(H,G)
        return H
    else:
        raise ValueError(__errorcolor__+"n must be a positive integer.")

def semidirect_product(A: CayleyGroup, B: CayleyGroup, f: AutomorphismFunction):
    n, m = A.order(), B.order()

    phi_list = f.phi if hasattr(f, "phi") else f

    G = []
    for a1 in range(n):
        row_a = A.cayley[a1]
        for b1 in range(m):
            left = [row_a[x] * m for x in phi_list[b1][:n]]
            row_b = B.cayley[b1]
            G.append([a + b for a in left for b in row_b])

    names_B = [str(b) for b in B.elements]
    names = [a + "," + b for a in map(str, A.elements) for b in names_B]

    return CayleyGroup(G, names, _skip_validation=True)


#################### ISOMORPHISMS ####################

def are_isomorphic(G: Group, H: Group) -> bool:
    """Returns True if the groups G and H are isomorphic, False otherwise."""
    if not isinstance(G, Group) or not isinstance(H, Group):
        raise TypeError(__errorcolor__ + "Both arguments must be instances of Group")
    return G.is_isomorphic_to(H)


#################### GENERATORS ####################

def cyclic_group(n):
    elements = range(n)
    G = []
    for i in elements:
        g = []
        for j in elements:
            g.append((i+j)%n)
        G.append(g)
    return CayleyGroup(G,_renaming_C(n),_skip_validation=True)

def symmetric_group(n):

    # List of all permutations
    perms = list(permutations(range(n)))

    # Dictionary permutation -> index
    index = {p: i for i, p in enumerate(perms)}

    # Table
    G = []

    for p in perms:
        fila = []
        for q in perms:
            fila.append(index[tuple(p[i] for i in q)])
        G.append(fila)

    return CayleyGroup(G,_renaming_S(n),_skip_validation=True)

def alternating_group(n):

    perms = [p for p in permutations(range(n)) if _sign(p) == 1]

    index = {p: i for i, p in enumerate(perms)}

    G = []

    for p in perms:
        fila = []
        for q in perms:
            fila.append(index[tuple(p[i] for i in q)])
        G.append(fila)

    return CayleyGroup(G,_renaming_A(n),_skip_validation=True)

def dihedric_group(n):

    elems = [(k,0) for k in range(n)] + [(k,1) for k in range(n)]

    index = {g:i for i,g in enumerate(elems)}

    G = []

    for (k,a) in elems:
        fila = []

        for (l,b) in elems:

            if a == 0:
                m = (k + l) % n
            else:
                m = (k - l) % n

            fila.append(index[(m, a ^ b)])

        G.append(fila)

    return CayleyGroup(G,_renaming_D(n),_skip_validation=True)

def quaternion_group():

    # Multiplication for the positive part
    base = {
        (0,0):( 1,0),
        (0,1):( 1,1),
        (0,2):( 1,2),
        (0,3):( 1,3),

        (1,0):( 1,1),
        (2,0):( 1,2),
        (3,0):( 1,3),

        (1,1):(-1,0),
        (2,2):(-1,0),
        (3,3):(-1,0),

        (1,2):( 1,3),
        (2,3):( 1,1),
        (3,1):( 1,2),

        (2,1):(-1,3),
        (3,2):(-1,1),
        (1,3):(-1,2),
    }

    def multiply(a, b):
        sa, xa = a
        sb, xb = b

        s, x = base[(xa, xb)]

        return (sa * sb * s, x)

    elements = [
        ( 1,0), (-1,0),
        ( 1,1), (-1,1),
        ( 1,2), (-1,2),
        ( 1,3), (-1,3)
    ]

    index = {g: i for i, g in enumerate(elements)}

    G = []

    for a in elements:
        fila = []

        for b in elements:
            fila.append(index[multiply(a, b)])

        G.append(fila)

    return CayleyGroup(G,_renaming_Q8(),_skip_validation=True)

def units_group(n):

    if n <= 1:
        raise ValueError("n must be greater than 1")
    
    elems = [x for x in range(1, n) if gcd(x, n) == 1]
    index = {g: i for i, g in enumerate(elems)}
    
    G = []
    for a in elems:
        fila = []
        for b in elems:
            fila.append(index[(a * b) % n])
        G.append(fila)
        
    return CayleyGroup(G,_renaming_U(n),_skip_validation=True)

def dicyclic_group(n):
    """
    Builds the Cayley table of the dicyclic group Dic_n (of order 4n).
    Presentation: <a, x | a^(2n) = 1, x^2 = a^n, x^-1 a x = a^-1>
    """
    if n < 1:
        raise ValueError(__errorcolor__+"n must be a positive integer")
        
    # Elements are pairs (k, e) with 0 <= k < 2n and e in {0, 1}
    # (k, 0) -> a^k
    # (k, 1) -> a^k * x
    elems = [(k, 0) for k in range(2 * n)] + [(k, 1) for k in range(2 * n)]
    index = {g: i for i, g in enumerate(elems)}
    
    G = []
    for (k, a) in elems:
        fila = []
        for (l, b) in elems:
            if a == 0:
                m = (k + l) % (2 * n)
                c = b
            else:
                if b == 0:
                    m = (k - l) % (2 * n)
                    c = 1
                else:
                    m = (k - l + n) % (2 * n)
                    c = 0
            fila.append(index[(m, c)])
        G.append(fila)
        
    return CayleyGroup(G,_renaming_Dic(n),_skip_validation=True)

def tetrahedral_group():
    """
    Full symmetry group of the tetrahedron. Isomorphic to S₄.
    """
    return CayleyGroup(symmetric_group(4).cayley,_skip_validation=True)

def octahedral_group():
    """
    Full symmetry group of the cube/octahedron. Isomorphic to S₄ × C₂.
    """
    return CayleyGroup((symmetric_group(4) * cyclic_group(2)).cayley,_skip_validation=True)

def icosahedral_group():
    """
    Full symmetry group of the icosahedron/dodecahedron. Isomorphic to A₅ × C₂.
    """
    return CayleyGroup((alternating_group(5) * cyclic_group(2)).cayley,_skip_validation=True)


#################### RENAMING HELPERS ####################

def _renaming_C(n):
    r = []
    if n >= 1:
        r.append(r"e")
        if n > 1:
            r.append(r"r")
            if n > 2:
                for i in range(2, n):
                    r.append(rf"r^{{{i}}}")
    return r

def _renaming_S(n):
    """
    Cycle notation names for S_n.
    Matches the element order of symmetric_group(n).
    """
    def tuple_to_cycle(p):
        visited = [False] * len(p)
        cycles = []
        for i in range(len(p)):
            if not visited[i]:
                curr = i
                cycle = []
                while not visited[curr]:
                    visited[curr] = True
                    cycle.append(curr + 1)  # 1-based representation (1..n)
                    curr = p[curr]
                if len(cycle) > 1:
                    cycles.append("(" + "".join(map(str, cycle)) + ")")
        return "".join(cycles) if cycles else "e"

    perms = list(permutations(range(n)))
    return [tuple_to_cycle(p) for p in perms]

def _renaming_A(n):
    """
    Cycle notation names for A_n.
    Matches the element order of alternating_group(n).
    """
    def tuple_to_cycle(p):
        visited = [False] * len(p)
        cycles = []
        for i in range(len(p)):
            if not visited[i]:
                curr = i
                cycle = []
                while not visited[curr]:
                    visited[curr] = True
                    cycle.append(curr + 1)
                    curr = p[curr]
                if len(cycle) > 1:
                    cycles.append("(" + "".join(map(str, cycle)) + ")")
        return "".join(cycles) if cycles else "e"

    perms = [p for p in permutations(range(n)) if _sign(p) == 1]
    return [tuple_to_cycle(p) for p in perms]

def _renaming_D(n):
    r = []
    # Rotations
    for k in range(n):
        if k == 0:
            r.append(r"e")
        elif k == 1:
            r.append(r"r")
        else:
            r.append(rf"r^{{{k}}}")
            
    # Reflections
    for k in range(n):
        if k == 0:
            r.append(r"s")
        elif k == 1:
            r.append(r"rs")
        else:
            r.append(rf"r^{{{k}}}s")
            
    return r

def _renaming_Q8():
    return ["1","-1","i","-i","j","-j","k","-k"]

def _renaming_U(n):
    return [str(x) for x in range(1, n) if gcd(x, n) == 1]

def _renaming_Dic(n):
    names = []
    for k in range(2 * n):
        if k == 0:
            names.append(r"e")
        elif k == 1:
            names.append(r"a")
        else:
            names.append(rf"a^{{{k}}}")
    for k in range(2 * n):
        if k == 0:
            names.append(r"x")
        elif k == 1:
            names.append(r"ax")
        else:
            names.append(rf"a^{{{k}}}x")
    return names

def _reset_renaming(G):
    l = _get_elements(G)
    D = {}
    for i in range(len(l)):
        D[l[i]]=i
    return _renamed_elements(G,D)