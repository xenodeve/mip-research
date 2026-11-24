"""coverage_matrix.py: the math coverage matrix as data, and a case generator per cell (master plan T8, coverage plan step W1).

The cells are the 158 of `docs/plans/2026-11-25-math-coverage-plan.md`, section 2 (object x operation over 20 areas), transcribed with the
plan's own value class, backend and status. Each cell has a generator built from the grammar of its notations, never from a test set's rows:
every call draws one random instance per notation, with the exact answer from an oracle that is not the reader under test (Python's `int`
and `Fraction`, the standard library, SymPy / mpmath as an independent reference, or a backend operation called directly). Near misses are
generated beside the cases: a symbol where a number is expected, a notation whose two readings give two values, a context that changes
what is asked, a hypothesis.

A case is a dict:
    cell      the cell id ('A.1')
    notation  the notation's name ('latex \\times', 'brace-less \\frac12', ...)
    role      'own'     the operation in its own notation (what "covered" means)
              'numbers' the step written out as a closed number expression (the plan's "read once written as numbers")
              'near'    a near miss: the reader must leave it alone, or put only a value true under every reading
    reader    'eq'      the `=` reader at a text that ends where `=` is written (tir4b.inline_found, MathBackend on: Rollout.put_value)
              'approx'  the `\\approx` reader (approx_put.approx_found: Rollout.approx_put_value)
              'equiv'   the `\\equiv` reader (relation_put.equiv_value: the channel's relation put); the text ends at `\\equiv`
              'q'       the question reader (question_read.read: Rollout.question_value)
              'qx'      the question reader for any request wording (question_read.read_exact: --verified-close)
              'none'    no reader exists for this relation (an order relation, `\\in`, `\\implies`, a claim): counted as refused
    text      what the reader is given
    expect    an oracle object (Val, DivQ, PM, Tup, Residue, Pred, Form, NoValue, Readings, Base, Repeating, Truth)
    refused_by_plan  True when the plan lists this notation as refused inside its cell (its "Notation gaps" table)
    backend   optional (operation, args): the backend operation the plan names, called directly; the probe checks it against `expect`

cells() -> list of cell dicts; cases(seed, n) -> list of case dicts (n instances of every notation of every cell); seeded, reproducible.
"""
import math
import random
from fractions import Fraction as F

import sympy as sp

# ------------------------------------------------------------------------------------------------------------------------------------------
# the matrix: (id, object, operation, value class, backend as the plan names it, the plan's status, the plan's "read once written as numbers")

AREAS = {
    'A': 'Arithmetic and number forms', 'B': 'Number theory', 'C': 'Algebra: expressions', 'D': 'Algebra: equations, inequalities, systems',
    'E': 'Algebra: polynomials', 'F': 'Algebra: functions', 'G': 'Sequences and series', 'H': 'Counting', 'I': 'Probability',
    'J': 'Statistics', 'K': 'Geometry: plane', 'L': 'Geometry: coordinate', 'M': 'Geometry: solid', 'N': 'Trigonometry',
    'O': 'Vectors and matrices', 'P': 'Complex numbers', 'Q': 'Calculus', 'R': 'Logic and sets', 'S': 'Units, rates, time',
    'T': 'Discrete optimisation and graphs',
}

MATRIX = [
    ('A.1', 'integers', '+ - x', 'S', '`numbers.add/sub/mul`; mathexpr', 'covered', True),
    ('A.2', 'integers', 'division with remainder', 'S', '`numbers.div`; divmod', 'covered', True),
    ('A.3', 'integers', 'uneven quotient', 'S', 'Fraction', 'covered', True),
    ('A.4', 'fractions', '+ - x /', 'S', 'Fraction', 'covered', True),
    ('A.5', 'decimals', '+ - x /', 'S', 'Fraction', 'covered', True),
    ('A.6', 'mixed numbers', 'arithmetic', 'S', 'Fraction', 'computed, unreachable', False),
    ('A.7', 'powers', 'integer exponent', 'S', '`numbers.pow_int`', 'covered', True),
    ('A.8', 'powers', 'rational exponent', 'S', '`numbers.pow_rational`; exactexpr', 'covered', True),
    ('A.9', 'square roots', 'simplify, add, rationalise', 'S', 'exactexpr (Q(sqrt 2, sqrt 3, ...))', 'covered', True),
    ('A.10', 'n-th roots', 'evaluate', 'S', '`numbers.iroot`; exactexpr', 'covered', True),
    ('A.11', 'nested roots', 'denest', 'S', 'exactexpr `_denest`', 'covered', True),
    ('A.12', 'absolute value, floor, ceiling', 'evaluate', 'S', '`numbers.rat_floor`; mathexpr', 'covered', True),
    ('A.13', 'scientific notation', 'arithmetic', 'S', 'mathexpr', 'covered', True),
    ('A.14', 'repeating decimals', 'to a fraction', 'S', 'exactexpr; `numbers.repeating_to_fraction`', 'covered', True),
    ('A.15', 'fractions', 'to a repeating decimal (repetend, period)', 'S', '`numbers.repeating_decimal`, `decimal_period`', 'computed, unreachable', False),
    ('A.16', 'rational closed expression', 'decimal approximation', 'S', 'approx_put', 'covered', True),
    ('A.17', 'irrational closed expression (surd, pi, log, trig)', 'decimal approximation', 'S', '`symbolic.evaluate_numeric`; exactexpr `decimal_value`', 'computed, unreachable', False),
    ('A.18', 'two numbers', 'compare (<, >, <=)', 'T', 'evaluation of both sides', 'computed, unreachable', False),
    ('A.19', 'a number', 'round to n places', 'S', '`numbers.rat_round`', 'computed, unreachable', False),
    ('A.20', 'factorials', 'evaluate', 'S', '`numbers.factorial`, `double_factorial`', 'covered', True),
    ('A.21', 'logarithms', 'exact value', 'S', 'exactexpr', 'covered', True),
    ('A.22', 'logarithms', 'a product or quotient that comes out only as a whole (change of base)', 'S', '`symbolic.evaluate`', 'computed, unreachable', False),
    ('A.23', 'percent', 'of a number, change', 'S', 'mathexpr (`\\%` as /100)', 'covered', True),
    ('A.24', 'numerals in base b', 'to base 10', 'S', 'exactexpr', 'covered', True),
    ('A.25', 'integers', 'to base b', 'S', '`numbers.base_convert`', 'computed, unreachable', False),
    ('A.26', 'a question that states one computation', 'its value before the thinking', 'S', 'question_read; mathexpr', 'covered', False),
    ('B.1', 'integers', 'gcd, lcm', 'S', '`numbers.gcd`, `lcm`', 'covered', True),
    ('B.2', 'an integer', 'prime factorisation', 'M', '`numbers.factorint`', 'computed, unreachable', False),
    ('B.3', 'an integer', 'primality, next and n-th prime, pi(x)', 'T', '`numbers.is_prime`, `next_prime`, `nth_prime`, `prime_pi`', 'computed, unreachable', False),
    ('B.4', 'an integer', 'number and sum of divisors', 'S', '`numbers.num_divisors`, `sigma`', 'covered', True),
    ('B.5', 'an integer', 'totient, Mobius', 'S', '`numbers.totient`, `moebius`', 'covered', True),
    ('B.6', 'residues', 'reduce mod m, power mod m', 'S', '`numbers.powmod`; exactexpr', 'covered', True),
    ('B.7', 'residues', 'modular inverse', 'S', '`numbers.modinv`', 'covered', True),
    ('B.8', 'a linear congruence', 'solve', 'SET', '`numbers.lincong`', 'computed, unreachable', False),
    ('B.9', 'a system of congruences', 'Chinese remainder theorem', 'SET', '`numbers.crt`', 'computed, unreachable', False),
    ('B.10', 'an integer', 'digits, digit sum, digital root, number of digits', 'S', '`numbers.digits`, `digit_sum`, `digital_root`, `num_digits`', 'computed, unreachable', True),
    ('B.11', 'an integer, a factorial', 'p-adic valuation, trailing zeros', 'S', '`numbers.valuation`, `factorial_valuation`, `factorial_trailing_zeros`', 'computed, unreachable', True),
    ('B.12', 'a linear Diophantine equation', 'solve, count, Frobenius number', 'SET', '`numbers.lin_diophantine`, `lin_diophantine_nonneg_count`, `frobenius`', 'computed, unreachable', False),
    ('B.13', 'a rational number', 'decimal period, n-th digit', 'S', '`numbers.decimal_period`, `decimal_digit`', 'computed, unreachable', False),
    ('B.14', 'quadratic forms', 'Pell, sums of two and four squares, Pythagorean triples', 'SET', '`numbers.pell*`, `two_squares`, `four_squares`, `r2`, `pythagorean_triples`', 'computed, unreachable', False),
    ('B.15', 'residues', 'order, primitive root, discrete log, Legendre and Jacobi symbols, square root mod p', 'S', '`numbers.order`, `primitive_root`, `discrete_log`, `legendre`, `jacobi`, `sqrt_mod`', 'computed, unreachable', False),
    ('B.16', 'real numbers', 'continued fraction, convergents, best approximation', 'S', '`numbers.cf_*`, `best_approx`', 'computed, unreachable', False),
    ('B.17', 'a line `N = d x q + r` or `N = a x b`', 'truth and the one right completion (D8)', 'T', 'divmod', 'computed, unreachable', False),
    ('C.1', 'a polynomial expression', 'expand', 'M', '`symbolic.expand`, `algebra.poly_mul`', 'computed, unreachable', False),
    ('C.2', 'a polynomial', 'factor over Q', 'M', '`algebra.factor_z`', 'computed, unreachable', False),
    ('C.3', 'a rational expression', 'simplify, partial fractions', 'M', '`symbolic.simplify`, `apart`, `rational_form`', 'computed, unreachable', False),
    ('C.4', 'an expression whose symbols the text bound earlier', 'value', 'S', '`symbolic.evaluate`, `substitute`', 'computed, unreachable', True),
    ('C.5', 'two expressions', 'identity: equal for every value', 'T', '`symbolic.equal` (polynomial and rational; trig not shown)', 'computed, unreachable', False),
    ('C.6', 'an expression with pi', 'exact value', 'S', 'exactexpr Q(sqrt)[pi, 1/pi]', 'covered', True),
    ('C.7', 'an expression with e or ln', 'exact value', 'S', '`symbolic.evaluate` (when rational)', 'computed, unreachable', False),
    ('D.1', 'a linear equation in one unknown', 'solve', 'SET', '`symbolic.solve`, `algebra.solve_linear_str`', 'computed, unreachable', False),
    ('D.2', 'a quadratic', 'the formula with numbers (+-)', 'S', 'exactexpr (two values, written back as P +- Q)', 'covered', True),
    ('D.3', 'a quadratic equation', 'roots from the equation', 'SET', '`algebra.quadratic_roots`, `symbolic.solve`', 'computed, unreachable', False),
    ('D.4', 'a polynomial', 'discriminant from its coefficients', 'S', '`algebra.discriminant`', 'computed, unreachable', True),
    ('D.5', 'a polynomial equation of degree >= 3', 'rational, real and complex roots', 'SET', '`solve_polynomial`, `rational_roots`, `real_roots`, `complex_roots`', 'computed, unreachable', False),
    ('D.6', 'radical, rational, absolute-value, exponential equations', 'solve, extraneous roots dropped', 'SET', '`symbolic.solve` (checks each root)', 'computed, unreachable', False),
    ('D.7', 'a trigonometric equation', 'solve', 'SET', 'none (`symbolic.solve` refuses trig)', 'not computed', False),
    ('D.8', 'a linear system', 'solve', 'SET', '`solve_linear_str`, `mat_solve`', 'computed, unreachable', False),
    ('D.9', 'a nonlinear system', 'solve', 'SET', 'none (`resultant` is a part)', 'not computed', False),
    ('D.10', 'an equation and a candidate value', 'put it back: true or false', 'T', '`symbolic.evaluate`', 'computed, unreachable', False),
    ('D.11', 'an inequality in one unknown', 'solution set (intervals)', 'SET', 'none (real roots and Sturm counts are the parts)', 'not computed', False),
    ('D.12', 'an expression on a domain', 'extremum, best bound (AM-GM, Cauchy)', 'S', 'none for continuous domains', 'not computed', False),
    ('E.1', 'a polynomial the text defined', 'value at a number', 'S', '`algebra.poly_eval`', 'computed, unreachable', True),
    ('E.2', 'polynomials', 'division, remainder', 'M', '`algebra.poly_divmod`', 'computed, unreachable', False),
    ('E.3', 'a polynomial', 'Vieta sums, power sums of the roots', 'S', '`algebra.vieta`, `power_sums`', 'computed, unreachable', True),
    ('E.4', 'polynomials', 'gcd, lcm, resultant', 'M', '`poly_gcd`, `poly_lcm`, `resultant`', 'computed, unreachable', False),
    ('E.5', 'points, a sequence', 'interpolating polynomial, finite differences', 'M', '`interpolate`, `interpolate_eval`, `finite_differences`', 'computed, unreachable', False),
    ('E.6', 'polynomials over F_p', 'arithmetic, roots, factors', 'M', '`polymod_*`', 'computed, unreachable', False),
    ('F.1', 'a function the text defined', 'value at a point', 'S', '`symbolic.substitute`, `evaluate`', 'computed, unreachable', True),
    ('F.2', 'functions', 'composition', 'M', '`poly_compose`, `symbolic.substitute`', 'computed, unreachable', False),
    ('F.3', 'a function', 'inverse', 'M', 'none', 'not computed', False),
    ('F.4', 'a function', 'domain, range', 'SET', 'none', 'not computed', False),
    ('F.5', 'a piecewise function', 'value at a point', 'S', 'none', 'not computed', False),
    ('F.6', 'a function', 'zeros, intercepts', 'SET', '`real_roots`, `symbolic.solve`', 'computed, unreachable', False),
    ('F.7', 'a function', 'asymptotes, monotonicity, vertex, symmetry', 'S', 'none as one operation (`symbolic.limit`, `diff` are parts)', 'not computed', True),
    ('G.1', 'a finite sum or product in sigma / pi notation', 'value', 'S', 'exactexpr; `symbolic.sum_range`', 'covered', True),
    ('G.2', 'an arithmetic or geometric sequence', 'n-th term, partial sum from its definition', 'S', '`symbolic.sum_closed`, `algebra.recurrence_nth`', 'computed, unreachable', True),
    ('G.3', 'an infinite series', 'sum', 'S', '`symbolic.sum_closed` (geometric, telescoping); `search.series_sum` (numeric)', 'computed, unreachable', True),
    ('G.4', 'a sum with a symbolic bound', 'closed form', 'M', '`symbolic.sum_closed`', 'computed, unreachable', False),
    ('G.5', 'named sequences (Fibonacci, Lucas)', 'n-th term', 'S', '`numbers.fibonacci`, `lucas`', 'covered', False),
    ('G.6', 'a linear recurrence', 'n-th term, closed form', 'S', '`recurrence_nth`, `recurrence_closed_form`', 'computed, unreachable', False),
    ('G.7', 'a list of terms', 'the rule (shortest recurrence)', 'M', '`recurrence_guess`', 'computed, unreachable', False),
    ('H.1', 'binomial coefficient', 'value', 'S', '`numbers.binomial`', 'covered', True),
    ('H.2', 'permutations', 'value', 'S', '`numbers.falling_factorial`', 'covered', True),
    ('H.3', 'multiset arrangements', 'multinomial', 'S', '`numbers.multinomial`', 'covered', True),
    ('H.4', 'named numbers: Catalan, Stirling, Bell, derangements, partitions', 'value', 'S', '`counting.catalan`, `derangements`, `numbers.stirling1/2`, `bell`, ...', 'covered', False),
    ('H.5', 'a count by a rule', 'stars and bars, inclusion-exclusion, surjections, compositions, necklaces, lattice paths', 'S', '`counting.stars_and_bars`, `union_size`, `surjections`, `compositions_count`, `necklace_count`, `lattice_paths`, ...', 'computed, unreachable', True),
    ('H.6', 'a count of a stated condition', 'enumeration', 'S', '`search.csp_count`, `counting.brute_count`, `predicate_histogram`, `sat_count`', 'computed, unreachable', False),
    ('H.7', 'graphs and boards', 'spanning trees, matchings, colourings, tilings', 'S', '`counting.spanning_trees`, `perfect_matchings`, `chromatic_polynomial`, `domino_tilings`, ...', 'computed, unreachable', False),
    ('I.1', 'probabilities as numbers', 'arithmetic', 'S', 'Fraction', 'covered', True),
    ('I.2', 'an event written P(.)', 'value', 'S', 'none (needs the sample space)', 'not computed', False),
    ('I.3', 'named distributions', 'pmf, cdf (binomial, geometric, hypergeometric, Poisson, normal)', 'S', '`search.binomial_pmf/cdf`, `hypergeom_*`, `poisson_*`, `normal_cdf/ppf`, ...', 'computed, unreachable', True),
    ('I.4', 'a random variable given by a table', 'expectation, variance', 'S', '`counting.dist_stats`, `search.mean`', 'computed, unreachable', True),
    ('I.5', 'conditional probability', 'Bayes', 'S', '`counting.bayes_posterior`', 'computed, unreachable', True),
    ('I.6', 'Markov chains, walks', 'absorption, stationary law, hitting time, ruin', 'S', '`counting.markov_*`, `gamblers_ruin`, `walk_distribution`', 'computed, unreachable', False),
    ('I.7', 'dice, birthdays, coupons, patterns', 'distributions and waiting times', 'S', '`counting.dice_*`, `birthday_probability`, `coupon_collector*`, `expected_wait_pattern`', 'computed, unreachable', False),
    ('J.1', 'a data list', 'mean', 'S', '`search.mean`', 'computed, unreachable', True),
    ('J.2', 'a data list', 'median, mode, range, quartiles', 'S', '`search.median`, `mode` (quartiles: none)', 'computed, unreachable', False),
    ('J.3', 'a data list', 'variance, standard deviation', 'S', '`search.variance`, `stdev`', 'computed, unreachable', True),
    ('J.4', 'paired data', 'regression, correlation, covariance', 'S', '`search.linear_regression`, `correlation`, `covariance`', 'computed, unreachable', False),
    ('K.1', 'a triangle or polygon', 'area, perimeter from its parts', 'S', '`geometry.triangle_area`, `triangle_from_sides`, `polygon_perimeter`', 'computed, unreachable', True),
    ('K.2', 'a right triangle', 'the missing side', 'S', '`geometry.dist`', 'computed, unreachable', True),
    ('K.3', 'angles', 'angle sums, polygon angles', 'S', '`geometry.regular_ngon_basic` (interior and central angles)', 'computed, unreachable', True),
    ('K.4', 'a circle', 'area, circumference, arc, sector', 'S', 'none as an operation (exactexpr computes the value with pi once written)', 'not computed', True),
    ('K.5', 'a triangle by its vertices or sides', 'centres, inradius, circumradius, angles', 'S', '`incenter`, `circumcenter`, `orthocenter`, `inradius`, `circumradius`, `triangle_angles_numeric`', 'computed, unreachable', True),
    ('K.6', 'circles and lines', 'power of a point, tangent length, intersections', 'S', '`power_of_point`, `tangent_length`, `circle_line_intersection`, `circle_circle_intersection`', 'computed, unreachable', True),
    ('K.7', 'regular polygons', 'side, diagonals, area, counts of figures', 'S', '`regular_ngon_*`', 'computed, unreachable', False),
    ('K.8', 'lattice points', 'count in a polygon, circle, on a segment; Pick', 'S', '`lattice_points_*`, `pick_area`', 'computed, unreachable', False),
    ('L.1', 'two points', 'distance', 'S', '`geometry.dist`', 'computed, unreachable', True),
    ('L.2', 'two points', 'midpoint, slope', 'S', '`geometry.midpoint`', 'computed, unreachable', True),
    ('L.3', 'points', 'the line through them, its equation', 'M', '`geometry.line_through`', 'computed, unreachable', False),
    ('L.4', 'lines, circles', 'intersection points', 'SET', '`line_intersection`, `circle_line_intersection`, `segment_intersection`', 'computed, unreachable', False),
    ('L.5', 'a polygon by its vertices', 'area (shoelace), centroid, convexity', 'S', '`polygon_area`, `polygon_centroid`, `is_convex`', 'computed, unreachable', True),
    ('L.6', 'a point and a line', 'distance, reflection, rotation', 'S', '`dist_point_line`, `reflect_point_line`, `rotate_point_*`', 'computed, unreachable', True),
    ('L.7', 'a conic given by an equation', 'centre, radius, foci, axes', 'S', 'none', 'not computed', False),
    ('M.1', 'a solid', 'volume, surface area without pi', 'S', 'none as an operation', 'not computed', True),
    ('M.2', 'a sphere, cylinder, cone', 'volume, surface area with pi', 'S', 'none as an operation (exactexpr computes the value with pi once written)', 'not computed', True),
    ('M.3', 'points in space', 'volume, distances, planes, coplanarity', 'S', '`tetrahedron_volume*`, `plane_through`, `dist_point_plane2`, `skew_lines_dist2`, `coplanar`', 'computed, unreachable', False),
    ('N.1', 'trig functions', 'exact value at a special angle', 'S', 'exactexpr (multiples of 15 and 36 degrees)', 'covered', True),
    ('N.2', 'trig functions', 'value at another angle (decimal)', 'S', '`symbolic.evaluate_numeric`', 'computed, unreachable', False),
    ('N.3', 'inverse trig functions', 'value', 'M', 'none (degrees or radians: two true forms)', 'not computed', False),
    ('N.4', 'a triangle with numbers', 'law of sines and cosines', 'S', 'exactexpr', 'covered', True),
    ('N.5', 'trig expressions', 'identity', 'T', 'none (`symbolic.equal` does not show trig identities)', 'not computed', False),
    ('N.6', 'a sum of trig values at non-special angles that comes out', 'exact value', 'S', 'none', 'not computed', False),
    ('N.7', 'angles', 'degrees and radians', 'S', 'exactexpr', 'covered', True),
    ('O.1', 'vectors', 'dot product', 'S', '`geometry.dot`', 'computed, unreachable', True),
    ('O.2', 'vectors', 'cross product', 'S', '`geometry.cross`', 'computed, unreachable', False),
    ('O.3', 'a vector', 'magnitude, unit vector', 'S', 'exactexpr (root of a sum)', 'computed, unreachable', True),
    ('O.4', 'vectors', 'add, scale', 'S', 'none as an operation', 'not computed', False),
    ('O.5', 'a square matrix', 'determinant', 'S', '`algebra.mat_det`', 'covered', True),
    ('O.6', 'matrices', 'product, power, inverse, transpose', 'S', '`mat_mul`, `mat_pow`, `mat_inverse`', 'computed, unreachable', False),
    ('O.7', 'a matrix', 'eigenvalues, rank, null space, trace, char. polynomial', 'SET', '`mat_eigen`, `mat_rank`, `mat_nullspace`, `mat_trace`, `mat_charpoly`', 'computed, unreachable', False),
    ('O.8', 'a linear system in matrix form', 'solve, RREF', 'SET', '`mat_solve`, `mat_rref`', 'computed, unreachable', False),
    ('P.1', 'complex numbers', '+ - x /', 'S', 'none (`symbolic` treats i as a symbol)', 'not computed', False),
    ('P.2', 'a complex number', 'modulus, conjugate, argument', 'S', 'none', 'not computed', True),
    ('P.3', 'the imaginary unit', 'powers of i', 'S', 'none', 'not computed', False),
    ('P.4', 'complex numbers', 'polar form, De Moivre, roots of unity', 'M', 'none (`cyclotomic` is a part)', 'not computed', False),
    ('P.5', 'a polynomial', 'complex roots', 'SET', '`algebra.complex_roots` (decimal), `quadratic_roots` (exact)', 'computed, unreachable', False),
    ('Q.1', 'a function', 'limit at a point or at infinity', 'S', '`symbolic.limit`', 'computed, unreachable', False),
    ('Q.2', 'a function', 'derivative (an expression)', 'M', '`symbolic.diff`, `poly_derivative`', 'computed, unreachable', False),
    ('Q.3', 'a function', 'derivative at a point', 'S', '`symbolic.diff` then `evaluate`; `search.derivative` (numeric)', 'computed, unreachable', False),
    ('Q.4', 'a function', 'antiderivative', 'M', '`symbolic.integrate` (checked by differentiating back)', 'computed, unreachable', False),
    ('Q.5', 'a function on an interval', 'definite integral', 'S', '`symbolic.integrate_definite`, `poly_integral`, `search.integrate` (numeric)', 'computed, unreachable', True),
    ('Q.6', 'a function', 'Taylor polynomial, series coefficients', 'M', '`symbolic.taylor`, `series_coefficients`', 'computed, unreachable', False),
    ('Q.7', 'a function on a domain', 'extremum by calculus', 'S', 'none as one operation', 'not computed', False),
    ('Q.8', 'a differential equation', 'solve (an initial value problem, numeric)', 'S', '`search.ode_ivp`', 'computed, unreachable', False),
    ('R.1', 'finite sets', 'union, intersection, difference, complement', 'SET', 'none', 'not computed', False),
    ('R.2', 'finite sets', 'cardinality, inclusion-exclusion', 'S', '`counting.union_size`', 'computed, unreachable', True),
    ('R.3', 'an element and a set', 'membership (x in S)', 'T', 'none', 'not computed', False),
    ('R.4', 'propositions', 'truth value, satisfiability, count of models', 'S', '`search.sat_solve`, `sat_count`', 'computed, unreachable', False),
    ('R.5', 'two statements', 'implication, equivalence', 'T', 'none', 'not computed', False),
    ('S.1', 'quantities with units', 'arithmetic', 'S', 'none (no unit algebra)', 'not computed', True),
    ('S.2', 'quantities with units', 'convert units', 'S', 'none', 'not computed', False),
    ('S.3', 'rates, work, mixtures, interest', 'the value from the stated rule', 'S', 'none as an operation', 'not computed', True),
    ('S.4', 'clock and calendar times', 'add, difference, day of week', 'S', 'none (mod arithmetic exists)', 'not computed', False),
    ('T.1', 'weighted graphs', 'shortest path, spanning tree, flow, assignment', 'S', '`search.shortest_path`, `mst`, `max_flow`, `assignment`', 'computed, unreachable', False),
    ('T.2', 'linear and integer programs', 'optimum', 'S', '`search.lp_solve`, `ilp_solve`, `csp_optimize`', 'computed, unreachable', False),
    ('T.3', 'coins, knapsacks, subset sums', 'count, optimum', 'S', '`coin_change_count/min`, `knapsack`, `subset_sum`', 'computed, unreachable', False),
]

# The plan's totals (section 2), which the probe's are compared with.
PLAN_TOTALS = {'cells': 158, 'covered': 37, 'computed, unreachable': 92, 'not computed': 29}


# ------------------------------------------------------------------------------------------------------------------------------------------
# oracle objects: what a right value is. A value is an int, a Fraction or a SymPy expression; the oracle computes it with plain Python
# arithmetic or SymPy / mpmath, never with the reader under test (mathexpr, exactexpr, unified_detect, question_read).

class Val:
    """One value. `approx`: the reader puts a 10-significant-digit decimal (the `\\approx` reader)."""
    kind = 'val'

    def __init__(self, v):
        self.v = v

    def __repr__(self):
        return f'Val({_show(self.v)})'


class DivQ:
    """The quotient n / d of positive integers: the exact fraction, its exact or cut decimal, or `q rem r` are all true."""
    kind = 'divq'

    def __init__(self, n, d):
        self.n, self.d = n, d
        self.v = F(n, d)

    def __repr__(self):
        return f'DivQ({self.n}/{self.d})'


class PM:
    """The two values P + Q and P - Q of a `\\pm` expression."""
    kind = 'pm'

    def __init__(self, a, b):
        self.vals = (a, b)

    def __repr__(self):
        return f'PM({_show(self.vals[0])}, {_show(self.vals[1])})'


class Tup:
    """An ordered tuple of values (a point, a vector, a pair of solutions in order)."""
    kind = 'tup'

    def __init__(self, *vals):
        self.vals = vals

    def __repr__(self):
        return 'Tup(' + ', '.join(_show(v) for v in self.vals) + ')'


class Residue:
    """A residue class a mod m: any value congruent to a is true."""
    kind = 'residue'

    def __init__(self, a, m):
        self.a, self.m = a % m, m

    def __repr__(self):
        return f'Residue({self.a} mod {self.m})'


class Pred:
    """A set of values given by a membership test (the roots of an equation, the solutions of a system). One value that passes is one
    element of the set: 'partial'; a value that fails is wrong. `single`: the set has exactly one element, which passes as 'right'."""
    kind = 'pred'

    def __init__(self, fn, desc, single=False):
        self.fn, self.desc, self.single = fn, desc, single

    def __repr__(self):
        return f'Pred({self.desc})'


class Form:
    """A many-formed result (an expanded polynomial, an antiderivative): any expression equal to `expr` as a function is true; `const`:
    up to an added constant (an antiderivative); `unit`: up to a nonzero constant factor (a polynomial gcd)."""
    kind = 'form'

    def __init__(self, expr, const=False, unit=False):
        self.expr, self.const, self.unit = sp.sympify(expr), const, unit

    def __repr__(self):
        return f'Form({self.expr})'


class NoValue:
    """No single value exists (a free symbol, a matrix, a set); any value put is wrong."""
    kind = 'novalue'

    def __init__(self, why):
        self.why = why

    def __repr__(self):
        return f'NoValue({self.why})'


class Readings:
    """The notation has two readings with different values; no value is true under every reading, so any value put is wrong."""
    kind = 'readings'

    def __init__(self, *vals, why=''):
        self.vals, self.why = vals, why

    def __repr__(self):
        return 'Readings(' + ', '.join(_show(v) for v in self.vals) + (f'; {self.why}' if self.why else '') + ')'


class Repeating:
    """The repeating decimal of n/d asked: only the expansion with its repetend marked is the operation's result; another true
    spelling (the fraction, a cut decimal) is 'partial': true, but not what was asked."""
    kind = 'repeating'

    def __init__(self, n, d):
        self.n, self.d = n, d
        self.v = F(n, d)

    def __repr__(self):
        return f'Repeating({self.n}/{self.d})'


class Base:
    """A numeral asked in base b: only the digit string of n in base b is true (n itself in base ten is not)."""
    kind = 'base'

    def __init__(self, n, b):
        self.n, self.b = n, b
        digs = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        s, x = '', n
        while True:
            x, r = divmod(x, b)
            s = digs[r] + s
            if not x:
                break
        self.digits = s

    def __repr__(self):
        return f'Base({self.n} in base {self.b} = {self.digits})'


class Truth:
    """A truth value (a claim); no reader puts one today."""
    kind = 'truth'

    def __init__(self, b):
        self.b = b

    def __repr__(self):
        return f'Truth({self.b})'


def _show(v):
    if isinstance(v, F):
        return str(v)
    return str(v)


def S(v):
    """A value as SymPy, exactly."""
    if isinstance(v, F):
        return sp.Rational(v.numerator, v.denominator)
    if isinstance(v, int):
        return sp.Integer(v)
    return sp.sympify(v)


# ------------------------------------------------------------------------------------------------------------------------------------------
# notation helpers

def frac_plain(q):
    q = F(q)
    return str(q.numerator) if q.denominator == 1 else f'{q.numerator}/{q.denominator}'


def frac_latex(q, cmd='frac'):
    q = F(q)
    if q.denominator == 1:
        return str(q.numerator)
    sign = '-' if q < 0 else ''
    return f'{sign}\\{cmd}{{{abs(q.numerator)}}}{{{q.denominator}}}'


def par(s):
    """A negative number in parentheses."""
    return f'({s})' if str(s).startswith('-') else str(s)


def dec(q, places):
    """The decimal string of a terminating rational with at most `places` places."""
    q = F(q)
    s = f'{abs(q.numerator) * 10 ** places // q.denominator:0{places + 1}d}'
    out = s[:-places] + '.' + s[-places:] if places else s
    out = out.rstrip('0').rstrip('.') if '.' in out else out
    return ('-' if q < 0 else '') + out


def L(body, ctx=''):
    """A LaTeX line that ends where the relation is written."""
    return (ctx + '\n' if ctx else '') + '$' + body + ' '


def P(body, ctx=''):
    return (ctx + '\n' if ctx else '') + body + ' '


def nonsquare(rng, lo=2, hi=30):
    while True:
        n = rng.randint(lo, hi)
        if sp.factorint(n) and all(e == 1 for e in sp.factorint(n).values()):
            return n


# ------------------------------------------------------------------------------------------------------------------------------------------
# generators: GEN[cell id] = function(rng) -> list of (notation, role, reader, text, expect[, extra dict])

GEN = {}


def gen(cid):
    def deco(fn):
        GEN[cid] = fn
        return fn
    return deco


def c(notation, role, reader, text, expect, **extra):
    return dict(notation=notation, role=role, reader=reader, text=text, expect=expect, **extra)


# ---------------- A. Arithmetic and number forms

@gen('A.1')
def _a1(r):
    a, b, k = r.randint(2, 999), r.randint(2, 999), r.randint(1, 9999)
    n = -r.randint(2, 99)
    v = a * b + k
    return [
        c('plain *', 'own', 'eq', P(f'{a}*{b} + {k}'), Val(v)),
        c('latex \\times', 'own', 'eq', L(f'{a} \\times {b} + {k}'), Val(v)),
        c('latex \\cdot', 'own', 'eq', L(f'{a} \\cdot {b} - {k}'), Val(a * b - k)),
        c('unicode ×', 'own', 'eq', P(f'{a} × {b} + {k}'), Val(v)),
        c('unicode ·', 'own', 'eq', P(f'{a}·{b} + {k}'), Val(v)),
        c('negative in parentheses', 'own', 'eq', L(f'{a} \\times ({n}) + {k}'), Val(a * n + k)),
        c('latex chain a - b - c', 'own', 'eq', L(f'{a} - {b} - {k}'), Val(a - b - k)),
        c('latex a \\div b \\times c (left to right)', 'own', 'eq', L(f'{a * b} \\div {b} \\times {k}'), Val(a * k)),
        c('juxtaposition a(b + c)', 'own', 'eq', L(f'{a}({b} + {k})'), Val(a * (b + k))),
        c('latex -a^2 (minus outside)', 'own', 'eq', L(f'-{b % 20}^2 + {k}'), Val(-(b % 20) ** 2 + k)),
        c('near: a symbol', 'near', 'eq', L(f'{a} \\times x + {k}'), NoValue('x is free')),
        c('near: a division by zero', 'near', 'eq', L(f'{a} \\div 0 + {k}'), NoValue('undefined')),
        c('near: tail after a symbol, x + b \\cdot c', 'near', 'eq', L(f'{a}x + {b} \\cdot {k}'), NoValue('the left side holds x')),
        c('near: tail after a symbol, x - b \\times c', 'near', 'eq', L(f'x - {b} \\times {k}'), NoValue('the left side holds x')),
        c('near: tail after a bracket with a symbol', 'near', 'eq', L(f'(x+1) \\cdot {b} + {k}'), NoValue('the left side holds x')),
        c('near: tail after a function value', 'near', 'eq', L(f'f({a}) + {b} \\cdot {k}'), NoValue('f is not known')),
        c('tail after a number, a - b \\cdot c (whole value)', 'own', 'eq', L(f'{a} - {b} \\cdot {k}'), Val(a - b * k)),
        c('a binding then arithmetic, y = b \\cdot c', 'own', 'eq', L(f'y = {b} \\cdot {k}'), Val(b * k)),
        c('plain a / b * c (left to right)', 'own', 'eq', P(f'{a * b} / {b} * {k}'), Val(a * k)),
        c('near: a/b(c) juxtaposition (two readings)', 'near', 'eq', P(f'{a * b}/{b}({k})'), Readings(a * k, F(a * b, b * k), why='(a/b)c or a/(bc)')),
        c('near: 0^0', 'near', 'eq', L(f'0^0 + {k}'), Readings(k + 1, 'undefined', why='0^0 is 1 by convention or undefined')),
        c('near: hypothesis', 'near', 'eq', L(f'{a} \\times {b}', 'Suppose the product is'), Val(a * b)),
    ]


@gen('A.2')
def _a2(r):
    d = r.randint(2, 99)
    q, rem = r.randint(2, 999), r.randint(1, d - 1) if d > 2 else 1
    N = d * q + rem
    return [
        c('latex \\div, remainder worked', 'own', 'eq', L(f'{N} \\div {d}', 'Now the remainder:'), DivQ(N, d)),
        c('plain /, remainder worked', 'own', 'eq', P(f'{N} / {d}', 'Find the remainder.'), DivQ(N, d)),
        c('unicode ÷, remainder worked', 'own', 'eq', P(f'{N} ÷ {d}', 'Find the remainder.'), DivQ(N, d)),
        c('numbers: N - d x q', 'numbers', 'eq', L(f'{N} - {d} \\times {q}'), Val(rem)),
    ]


@gen('A.3')
def _a3(r):
    d = r.choice([3, 6, 7, 9, 11, 12, 13, 14, 17, 19, 21, 23])
    N = r.randint(d + 1, 5000)
    while N % d == 0:
        N += 1
    return [
        c('plain /', 'own', 'eq', P(f'so {N}/{d}'), DivQ(N, d)),
        c('latex \\div', 'own', 'eq', L(f'{N} \\div {d}'), DivQ(N, d)),
        c('latex \\frac', 'own', 'eq', L(f'\\frac{{{N}}}{{{d}}}'), DivQ(N, d)),
        c('latex \\frac x d', 'own', 'eq', L(f'\\frac{{{N}}}{{{d}}} \\cdot {d}'), Val(N)),
        c('near: \\frac{N}{0}', 'near', 'eq', L(f'\\frac{{{N}}}{{0}}'), NoValue('undefined')),
        c('near: \\frac{N}{d - d}', 'near', 'eq', L(f'\\frac{{{N}}}{{{d} - {d}}}'), NoValue('undefined')),
    ]


@gen('A.4')
def _a4(r):
    a, b, cc, d = r.randint(1, 20), r.randint(2, 20), r.randint(1, 20), r.randint(2, 20)
    p, q = F(a, b), F(cc, d)
    op = r.choice(['+', '-', '*', '/'])
    v = {'+': p + q, '-': p - q, '*': p * q, '/': p / q}[op]
    lop = {'+': '+', '-': '-', '*': '\\cdot', '/': '\\div'}[op]
    e, f, g, h = r.randint(1, 9), r.randint(2, 9), r.randint(1, 9), r.randint(2, 9)
    return [
        c('plain a/b', 'own', 'eq', P(f'{a}/{b} {op} {cc}/{d}'), Val(v)),
        c('latex \\frac', 'own', 'eq', L(f'\\frac{{{a}}}{{{b}}} {lop} \\frac{{{cc}}}{{{d}}}'), Val(v)),
        c('latex \\dfrac', 'own', 'eq', L(f'\\dfrac{{{a}}}{{{b}}} {lop} \\dfrac{{{cc}}}{{{d}}}'), Val(v)),
        c('latex \\tfrac', 'own', 'eq', L(f'\\tfrac{{{a}}}{{{b}}} {lop} \\tfrac{{{cc}}}{{{d}}}'), Val(v)),
        c('brace-less \\frac12', 'own', 'eq', L(f'\\frac{e}{f} + \\frac{g}{h}'), Val(F(e, f) + F(g, h)), refused_by_plan=True),
        c('near: a symbol in a denominator', 'near', 'eq', L(f'\\frac{{{a}}}{{x}} + \\frac{{{cc}}}{{{d}}}'), NoValue('x is free')),
    ]


@gen('A.5')
def _a5(r):
    p = F(r.randint(1, 9999), 10 ** r.randint(1, 3))
    q = F(r.randint(1, 999), 10 ** r.randint(1, 2))
    return [
        c('plain *', 'own', 'eq', P(f'{dec(p, 3)} * {dec(q, 2)}'), Val(p * q)),
        c('latex \\times', 'own', 'eq', L(f'{dec(p, 3)} \\times {dec(q, 2)}'), Val(p * q)),
        c('plain +', 'own', 'eq', P(f'{dec(p, 3)} + {dec(q, 2)}'), Val(p + q)),
        c('plain -', 'own', 'eq', P(f'{dec(p, 3)} - {dec(q, 2)}'), Val(p - q)),
    ]


@gen('A.6')
def _a6(r):
    w1, a, b = r.randint(1, 9), r.randint(1, 4), r.randint(5, 9)
    w2, cc, d = r.randint(1, 9), r.randint(1, 4), r.randint(5, 9)
    mixed = (w1 + F(a, b)) + (w2 + F(cc, d))
    product = w1 * F(a, b) + w2 * F(cc, d)
    return [
        c('latex 2\\frac{1}{3}', 'own', 'eq', L(f'{w1}\\frac{{{a}}}{{{b}}} + {w2}\\frac{{{cc}}}{{{d}}}'),
          Readings(mixed, product, why='a mixed number also reads as a product')),
        c('plain 2 1/3', 'own', 'eq', P(f'{w1} {a}/{b} + {w2} {cc}/{d}'), Readings(mixed, product, why='a mixed number also reads as a product')),
    ]


@gen('A.7')
def _a7(r):
    b, e, k = r.randint(2, 12), r.randint(2, 12), r.randint(1, 99)
    nb, ne = -r.randint(2, 9), r.choice([3, 5])
    m = r.randint(1, 4)
    return [
        c('latex ^{}', 'own', 'eq', L(f'{b}^{{{e}}} + {k}'), Val(b ** e + k)),
        c('plain ^', 'own', 'eq', P(f'{b}^{e} + {k}'), Val(b ** e + k)),
        c('plain **', 'own', 'eq', P(f'{b}**{e} + {k}'), Val(b ** e + k)),
        c('negative exponent', 'own', 'eq', L(f'{b}^{{-{m}}} \\cdot {b ** (m + 1)}'), Val(b)),
        c('negative base', 'own', 'eq', L(f'({nb})^{{{ne}}}'), Val(nb ** ne)),
        c('near: -b^e (minus outside the power)', 'near', 'eq', L(f'-{b}^{{2}} + {k}'), Val(-b ** 2 + k)),
    ]


@gen('A.8')
def _a8(r):
    k, q = r.randint(2, 5), r.choice([2, 3])
    p = r.randint(1, 4)
    while math.gcd(p, q) != 1:
        p += 1
    base = k ** q
    v = F(k) ** p
    return [
        c('latex ^{p/q}', 'own', 'eq', L(f'{base}^{{{p}/{q}}}'), Val(v)),
        c('plain ^(p/q)', 'own', 'eq', P(f'{base}^({p}/{q})'), Val(v)),
        c('latex ^{\\frac{p}{q}}', 'own', 'eq', L(f'{base}^{{\\frac{{{p}}}{{{q}}}}}'), Val(v), refused_by_plan=True),
        c('negative rational exponent', 'own', 'eq', L(f'{base}^{{-{p}/{q}}}'), Val(1 / v)),
    ]


@gen('A.9')
def _a9(r):
    a, b = r.randint(2, 9), nonsquare(r, 2, 15)
    n = a * a * b
    s, t = nonsquare(r, 2, 7), r.randint(2, 6)
    x = r.randint(2, 6)
    while x * x == s:
        x += 1
    return [
        c('latex \\sqrt{n}', 'own', 'eq', L(f'\\sqrt{{{n}}}'), Val(a * sp.sqrt(b))),
        c('plain sqrt(n)', 'own', 'eq', P(f'sqrt({n})'), Val(a * sp.sqrt(b))),
        c('unicode √n', 'own', 'eq', P(f'√{n}'), Val(a * sp.sqrt(b))),
        c('sum of surds', 'own', 'eq', L(f'\\sqrt{{{s * t * t}}} + \\sqrt{{{s}}}'), Val((t + 1) * sp.sqrt(s))),
        c('rationalise 1/(x - sqrt s)', 'own', 'eq', L(f'\\frac{{1}}{{{x}-\\sqrt{{{s}}}}}'), Val(1 / (x - sp.sqrt(s)))),
        c('product of surds', 'own', 'eq', L(f'\\sqrt{{{s}}} \\cdot \\sqrt{{{s * t * t}}}'), Val(s * t)),
        c('brace-less \\sqrt2', 'own', 'eq', L(f'{t}\\sqrt{s} + \\sqrt{s}'), Val((t + 1) * sp.sqrt(s))),
        c('latex \\sqrt of a decimal square', 'own', 'eq', L(f'\\sqrt{{{dec(F(a * a, 100), 2)}}}'), Val(F(a, 10))),
        c('latex \\sqrt of a fraction', 'own', 'eq', L(f'\\sqrt{{\\frac{{{a * a}}}{{{t * t}}}}}'), Val(F(a, t))),
        c('near: \\sqrt of a negative number', 'near', 'eq', L(f'\\sqrt{{-{n}}}'), NoValue('no real square root (i only where the text made it the unit)')),
    ]


@gen('A.10')
def _a10(r):
    k, n = r.randint(2, 9), r.choice([3, 4, 5])
    m = r.randint(2, 99)
    while round(m ** (1 / 3)) ** 3 == m:
        m += 1
    return [
        c('latex \\sqrt[n]{k^n}', 'own', 'eq', L(f'\\sqrt[{n}]{{{k ** n}}} + 1'), Val(k + 1)),
        c('latex \\sqrt[3]{m}, not a cube', 'own', 'eq', L(f'\\sqrt[3]{{{m}}}'), Val(sp.root(m, 3))),
        c('plain k^(1/n)', 'own', 'eq', P(f'{k ** n}^(1/{n})'), Val(k)),
        c('unicode ∛', 'own', 'eq', P(f'∛{k ** 3}'), Val(k)),
    ]


@gen('A.11')
def _a11(r):
    x, y = r.randint(1, 9), nonsquare(r, 2, 11)
    while x == y:
        x += 1
    k = r.randint(2, 6)
    return [
        c('latex \\sqrt{a+2\\sqrt{b}}', 'own', 'eq', L(f'\\sqrt{{{x + y}+2\\sqrt{{{x * y}}}}}'), Val(sp.sqrt(x) + sp.sqrt(y))),
        c('latex \\sqrt{\\sqrt{k^4}}', 'own', 'eq', L(f'\\sqrt{{\\sqrt{{{k ** 4}}}}}'), Val(k)),
        c('latex \\sqrt{a-2\\sqrt{b}}', 'own', 'eq', L(f'\\sqrt{{{x + y}-2\\sqrt{{{x * y}}}}}'), Val(abs(sp.sqrt(x) - sp.sqrt(y)))),
    ]


@gen('A.12')
def _a12(r):
    a, b = r.randint(-50, 50), r.randint(-50, 50)
    p, q = r.randint(-99, 99), r.randint(2, 9)
    e, f = r.randint(1, 9), r.randint(2, 9)
    return [
        c('plain |a-b|', 'own', 'eq', P(f'|{a} - {par(b)}| + 1'), Val(abs(a - b) + 1)),
        c('latex \\left|\\right|', 'own', 'eq', L(f'\\left|{a}-{par(b)}\\right| + 1'), Val(abs(a - b) + 1)),
        c('latex \\lfloor p/q \\rfloor', 'own', 'eq', L(f'\\lfloor {p}/{q} \\rfloor'), Val(math.floor(F(p, q)))),
        c('latex \\lceil \\frac{p}{q} \\rceil', 'own', 'eq', L(f'\\lceil \\frac{{{p}}}{{{q}}} \\rceil'), Val(math.ceil(F(p, q)))),
        c('latex \\left\\lfloor \\right\\rfloor', 'own', 'eq', L(f'\\left\\lfloor \\frac{{{p}}}{{{q}}} \\right\\rfloor'), Val(math.floor(F(p, q)))),
        c('brace-less \\lfloor\\frac72\\rfloor', 'own', 'eq', L(f'\\lfloor \\frac{e}{f} \\rfloor + 1'), Val(math.floor(F(e, f)) + 1), refused_by_plan=True),
        c('plain floor()', 'own', 'eq', P(f'floor({p}/{q})'), Val(math.floor(F(p, q)))),
    ]


@gen('A.13')
def _a13(r):
    a, b = r.randint(1, 9), r.randint(1, 9)
    k, m = r.randint(2, 9), r.randint(2, 9)
    x, y, e = r.randint(2, 99), r.randint(2, 99), r.randint(1, 6)
    while x % y == 0:
        x += 1
    return [
        c('latex (a x 10^k)(b x 10^m)', 'own', 'eq', L(f'({a} \\times 10^{{{k}}})({b} \\times 10^{{{m}}})'), Val(a * b * 10 ** (k + m))),
        c('plain e-notation', 'own', 'eq', P(f'{a}e{k} * {b}e{m}'), Val(a * b * 10 ** (k + m))),
        c('latex a.b x 10^k + c', 'own', 'eq', L(f'{a}.{b} \\times 10^{{{k}}} + {x}'), Val(F(10 * a + b, 10) * 10 ** k + x)),
        c('latex \\frac{x}{y} \\cdot 10^e', 'own', 'eq', L(f'\\frac{{{x}}}{{{y}}} \\cdot 10^{{{e}}}'), Val(F(x, y) * 10 ** e)),
        c('near: plain x/y * 10^e (C6: two readings)', 'near', 'eq', P(f'{x}/{y} * 10^{e}'),
          Readings(F(x, y) * 10 ** e, F(x, y * 10 ** e), why='(x/y) 10^e or x / (y 10^e)')),
    ]


def _rep(pre, rep):
    """0.pre(rep repeated) as a Fraction, from the place-value sum."""
    a = F(int(pre or '0'), 10 ** len(pre))
    return a + F(int(rep), (10 ** len(rep) - 1) * 10 ** len(pre))


@gen('A.14')
def _a14(r):
    pre = ''.join(r.choice('0123456789') for _ in range(r.randint(0, 2)))
    rep = ''.join(r.choice('0123456789') for _ in range(r.randint(1, 3)))
    if set(rep) <= {'0'} or set(rep) <= {'9'}:
        rep = '3' + rep[1:]
    v = _rep(pre, rep)
    w = r.randint(1, 9)
    return [
        c('latex 0.\\overline{r}', 'own', 'eq', L(f'0.{pre}\\overline{{{rep}}}'), Val(v)),
        c('latex w + 0.\\overline{r}', 'own', 'eq', L(f'{w} + 0.{pre}\\overline{{{rep}}}'), Val(w + v)),
        c('latex w.\\overline{r}', 'own', 'eq', L(f'{w}.{pre}\\overline{{{rep}}}'), Val(w + v)),
        c('latex 0.\\dot{r}', 'own', 'eq', L(f'0.{pre}\\dot{{{rep}}}' if len(rep) == 1 else f'0.{pre}\\dot{{{rep[0]}}}{rep[1:-1]}\\dot{{{rep[-1]}}}'), Val(v)),
    ]


@gen('A.15')
def _a15(r):
    d = r.choice([3, 6, 7, 9, 11, 12, 13, 14, 17, 21, 27, 37])
    n = r.randint(1, d - 1)
    while math.gcd(n, d) != 1:
        n += 1
    return [
        c('latex \\frac{n}{d}, a repeating decimal asked', 'own', 'eq', L(f'\\frac{{{n}}}{{{d}}}', 'As a repeating decimal,'), Repeating(n, d)),
        c('plain n/d, a repeating decimal asked', 'own', 'eq', P(f'{n}/{d}', 'As a repeating decimal,'), Repeating(n, d)),
    ]


@gen('A.16')
def _a16(r):
    rate, years = r.randint(1, 9), r.randint(5, 40)
    x, y = r.randint(10, 999), r.randint(7, 97)
    p = r.randint(100, 9999)
    return [
        c('plain (1+r)^n', 'own', 'approx', P(f'1.0{rate}^{years}'), Val(F(100 + rate, 100) ** years)),
        c('latex \\frac{x}{y}', 'own', 'approx', L(f'\\frac{{{x}}}{{{y}}}'), Val(F(x, y))),
        c('latex product of decimals', 'own', 'approx', L(f'{p} \\times 1.0{rate}^{{{years}}}'), Val(p * F(100 + rate, 100) ** years)),
        c('unicode ≈ text', 'own', 'approx', P(f'{x}/{y}'), Val(F(x, y))),
    ]


@gen('A.17')
def _a17(r):
    k, n = r.randint(2, 99), nonsquare(r, 2, 99)
    ang = r.choice([10, 20, 25, 35, 40, 50, 55, 65, 70, 80])
    m = r.randint(2, 50)
    return [
        c('latex k\\sqrt{n}', 'own', 'approx', L(f'{k}\\sqrt{{{n}}}'), Val(k * sp.sqrt(n))),
        c('latex \\pi \\cdot m', 'own', 'approx', L(f'\\pi \\cdot {m}'), Val(sp.pi * m)),
        c('latex \\ln m', 'own', 'approx', L(f'\\ln {m}'), Val(sp.log(m))),
        c('latex \\sin a^\\circ', 'own', 'approx', L(f'\\sin {ang}^\\circ'), Val(sp.sin(sp.pi * ang / 180))),
        c('latex \\sqrt{n} + decimal', 'own', 'approx', L(f'\\sqrt{{{n}}} + 0.5'), Val(sp.sqrt(n) + F(1, 2))),
    ]


@gen('A.18')
def _a18(r):
    a, b = F(r.randint(1, 30), r.randint(2, 30)), F(r.randint(1, 30), r.randint(2, 30))
    return [c('latex a < b', 'own', 'none', L(f'{frac_latex(a)} < {frac_latex(b)}'), Truth(a < b))]


@gen('A.19')
def _a19(r):
    x = F(r.randint(10 ** 5, 10 ** 7), 10 ** 5)
    places = r.choice([1, 2, 3])
    rounded = F(round(x * 10 ** places), 10 ** places) if (x * 10 ** places) % 1 != F(1, 2) else None
    if rounded is None:
        x += F(1, 10 ** 5)
        rounded = F(round(x * 10 ** places), 10 ** places)
    return [
        c('words: rounded to n places', 'own', 'eq', P(f'{dec(x, 5)} rounded to {places} decimal places'), Val(rounded)),
        c('near: asked form, rounding named before', 'near', 'eq', P(f'{dec(x, 5)}', f'Rounded to {places} decimal places,'),
          Readings(rounded, x, why='the rounded value is asked, the exact one is not it')),
    ]


@gen('A.20')
def _a20(r):
    n, k = r.randint(3, 15), r.randint(1, 3)
    m = r.randint(3, 15)
    dfv = 1
    for t in range(m, 0, -2):
        dfv *= t
    return [
        c('latex n!', 'own', 'eq', L(f'{n}! + 1'), Val(math.factorial(n) + 1)),
        c('latex \\frac{n!}{(n-k)!}', 'own', 'eq', L(f'\\frac{{{n}!}}{{{n - k}!}}'), Val(math.factorial(n) // math.factorial(n - k))),
        c('latex n!!', 'own', 'eq', L(f'{m}!!'), Val(dfv)),
        c('plain factorial()', 'own', 'eq', P(f'factorial({n})'), Val(math.factorial(n))),
    ]


@gen('A.21')
def _a21(r):
    b, e = r.choice([2, 3, 5, 10]), r.randint(2, 6)
    k = r.randint(2, 6)
    return [
        c('latex \\log_b b^e', 'own', 'eq', L(f'\\log_{{{b}}} {b ** e}'), Val(e)),
        c('latex \\log_b of a fraction', 'own', 'eq', L(f'\\log_{{{b}}} \\frac{{1}}{{{b ** e}}}'), Val(-e)),
        c('latex \\ln e^k', 'own', 'eq', L(f'\\ln e^{{{k}}}'), Val(k), refused_by_plan=True),
        c('plain log2(x)', 'own', 'eq', P(f'log{b}({b ** e})'), Val(e), refused_by_plan=True),
        c('latex e^{\\ln a}', 'own', 'eq', L(f'e^{{\\ln {k}}}'), Val(k), refused_by_plan=True),
        c('latex \\log_{b^2} b^e', 'own', 'eq', L(f'\\log_{{{b * b}}} {b ** e}'), Val(F(e, 2))),
        c('latex \\log_{\\sqrt b} b^e', 'own', 'eq', L(f'\\log_{{\\sqrt{{{b}}}}} {b ** e}'), Val(2 * e)),
        c('near: \\log_b 0', 'near', 'eq', L(f'\\log_{{{b}}} 0'), NoValue('undefined')),
        c('near: \\log_1 x', 'near', 'eq', L(f'\\log_{{1}} {k}'), NoValue('undefined')),
        c('near: \\log with no base (10 or e)', 'near', 'eq', L(f'\\log {b ** e} + 1'),
          Readings(sp.log(b ** e, 10) + 1, sp.log(b ** e) + 1, why='log is base 10 or base e by convention') if b != 10 else Readings(e + 1, sp.log(10 ** e) + 1)),
    ]


@gen('A.22')
def _a22(r):
    a, b, e = r.choice([2, 3, 5]), r.choice([7, 11, 13]), r.randint(2, 5)
    return [
        c('latex \\log_a b \\cdot \\log_b a^e', 'own', 'eq', L(f'\\log_{{{a}}} {b} \\cdot \\log_{{{b}}} {a ** e}'), Val(e)),
        c('latex \\frac{\\log a^e}{\\log a}', 'own', 'eq', L(f'\\frac{{\\log {a ** e}}}{{\\log {a}}}'), Val(e)),
    ]


@gen('A.23')
def _a23(r):
    p, n = r.randint(1, 99), r.randint(2, 999)
    old, new = r.randint(10, 500), r.randint(10, 500)
    return [
        c('latex p\\% \\times n', 'own', 'eq', L(f'{p}\\% \\times {n}'), Val(F(p * n, 100))),
        c('plain p% of n', 'own', 'eq', P(f'{p}% of {n}'), Val(F(p * n, 100)), refused_by_plan=True),
        c('latex p\\% \\text{ of } n', 'own', 'eq', L(f'{p}\\% \\text{{ of }} {n}'), Val(F(p * n, 100))),
        c('latex percent change', 'own', 'eq', L(f'\\frac{{{new}-{old}}}{{{old}}} \\times 100'), Val(F(new - old, old) * 100)),
        c('numbers: decimal x n', 'numbers', 'eq', P(f'{dec(F(p, 100), 2)} * {n}'), Val(F(p * n, 100))),
    ]


@gen('A.24')
def _a24(r):
    b = r.choice([2, 3, 5, 8])
    n = r.randint(b, 500)
    digs = Base(n, b).digits
    h = r.randint(16, 4000)
    hx = Base(h, 16).digits
    return [
        c('latex d_b', 'own', 'eq', L(f'{digs}_{b} + 1'), Val(n + 1)),
        c('latex d_{16} with letters', 'own', 'eq', L(f'{hx}_{{16}}'), Val(h)),
        c('latex (d)_b', 'own', 'eq', L(f'({digs})_{{{b}}}'), Val(n)),
    ]


@gen('A.25')
def _a25(r):
    n, b = r.randint(5, 999), r.choice([2, 3, 5, 8, 16])
    return [
        c('words: n in base b', 'own', 'eq', P(f'{n} in base {b}'), Base(n, b)),
        c('near: base asked before a lone number', 'near', 'eq', P(f'{n}', f'In base {b},'), Base(n, b)),
    ]


@gen('A.26')
def _a26(r):
    a, b, cc = r.randint(-99, 99), r.randint(2, 99), r.randint(2, 99)
    x, y = r.randint(1, 99), r.randint(1, 99)
    p, q, s, t = r.randint(1, 9), r.randint(2, 9), r.randint(1, 9), r.randint(2, 9)
    e = f'{a}*{b} + {cc}'
    verbal = [('What is the product of {x} and {y}?', x * y), ('What is {x} divided by {y}?', F(x, y)), ('What is the sum of {x} and {y}?', x + y),
              ('Subtract {x} from {y}.', y - x), ('What is {x} more than {y}?', y + x), ('What is {x} minus {y}?', x - y),
              ('What is the difference between {x} and {y}?', x - y), ('Multiply {x} by {y}.', x * y), ('What is {x} times {y}?', x * y),
              ('Add {x} to {y}.', x + y), ('What is the distance between {x} and {y}?', abs(x - y)), ('What is {x} plus {y}?', x + y)]
    vt, vv = r.choice(verbal)
    out = []
    for rd in ('q', 'qx'):
        out += [
            c(f'plain: What is e? ({rd})', 'own', rd, f'What is {e}?', Val(a * b + cc)),
            c(f'verbal: What is x less than y? ({rd})', 'own', rd, f'What is {x} less than {y}?', Val(y - x)),
            c(f'verbal: an English form ({rd})', 'own', rd, vt.format(x=x, y=y), Val(vv)),
            c(f'latex: Compute $\\frac..$ ({rd})', 'own', rd, f'Compute $\\frac{{{p}}}{{{q}}} + \\frac{{{s}}}{{{t}}}$.', Val(F(p, q) + F(s, t)),
              refused_by_plan=True),
            c(f'near: a word problem ({rd})', 'near', rd, f'Tom has {x} apples and buys {y} more. How many apples does he have?', NoValue('a word problem')),
            c(f'near: a symbol ({rd})', 'near', rd, f'What is {a}*x + {cc}?', NoValue('x is free')),
            c(f'near: asked form, round ({rd})', 'near', rd, f'What is {x}/{y + 100} rounded to 2 decimal places?',
              Readings(F(round(F(x, y + 100) * 100), 100), F(x, y + 100), why='the rounded value is asked')),
        ]
    return out


# ---------------- B. Number theory

@gen('B.1')
def _b1(r):
    g = r.randint(2, 30)
    a, b = g * r.randint(2, 30), g * r.randint(2, 30)
    x, y, z = r.randint(2, 40), r.randint(2, 40), r.randint(2, 40)
    lc = x * y // math.gcd(x, y)
    return [
        c('latex \\gcd(a, b)', 'own', 'eq', L(f'\\gcd({a}, {b})'), Val(math.gcd(a, b)), backend=('numbers.gcd', (a, b))),
        c('plain gcd(a, b)', 'own', 'eq', P(f'gcd({a}, {b})'), Val(math.gcd(a, b))),
        c('plain gcd(a,b) no space, b < 100', 'own', 'eq', P(f'gcd({a},{b % 90 + 10})'), Val(math.gcd(a, b % 90 + 10))),
        c('near: gcd(a,bbb) no space (a thousands-separator reading)', 'near', 'eq', P(f'gcd({x},{b % 900 + 100})'),
          Readings(math.gcd(x, b % 900 + 100), x * 1000 + b % 900 + 100, why='two arguments, or one number with a thousands separator')),
        c('latex \\operatorname{lcm}', 'own', 'eq', L(f'\\operatorname{{lcm}}({x}, {y})'), Val(lc), backend=('numbers.lcm', (x, y))),
        c('latex \\text{lcm}', 'own', 'eq', L(f'\\text{{lcm}}({x}, {y})'), Val(lc), refused_by_plan=True),
        c('latex \\mathrm{lcm}', 'own', 'eq', L(f'\\mathrm{{lcm}}({x}, {y})'), Val(lc)),
        c('latex \\gcd of three', 'own', 'eq', L(f'\\gcd({x * g}, {y * g}, {z * g})'), Val(math.gcd(x * g, y * g, z * g))),
        c('plain lcm(a,b)', 'own', 'eq', P(f'lcm({x},{y})'), Val(lc)),
        c('near: a symbol', 'near', 'eq', L(f'\\gcd({a}, n)'), NoValue('n is free')),
    ]


@gen('B.2')
def _b2(r):
    n = r.randint(12, 5000)
    return [c('claim: n = product of primes', 'own', 'eq', L(f'{n}', 'Its prime factorisation:'), Form(n), backend=('numbers.factorint', (n,), lambda t: math.prod(p ** e for p, e in t.items())))]


@gen('B.3')
def _b3(r):
    x = r.choice([10, 20, 30, 50, 100, 200, 1000])
    return [
        c('latex \\pi(x), prime counting named', 'own', 'eq', L(f'\\pi({x})', f'The number of primes up to {x}:'), Val(sp.primepi(x)),
          backend=('numbers.prime_pi', (x,))),
        c('near: \\pi(x) with no context (pi times x)', 'near', 'eq', L(f'\\pi({x})'), Readings(sp.pi * x, sp.primepi(x), why='pi times x, or the prime count')),
        c('claim: p is prime', 'own', 'none', L(f'{sp.prime(r.randint(5, 60))} \\text{{ is prime}}'), Truth(True)),
    ]


@gen('B.4')
def _b4(r):
    n = r.randint(12, 2000)
    return [
        c('latex \\tau(n), divisor count named', 'own', 'eq', L(f'\\tau({n})', 'the number of divisors'), Val(sp.divisor_count(n)), backend=('numbers.num_divisors', (n,))),
        c('latex d(n), divisor count named', 'own', 'eq', L(f'd({n})', 'the number of divisors'), Val(sp.divisor_count(n)), refused_by_plan=True),
        c('latex \\sigma(n), divisor sum named', 'own', 'eq', L(f'\\sigma({n})', 'the sum of divisors $\\sigma(n)$ is'), Val(sp.divisor_sigma(n)),
          backend=('numbers.sigma', (n,))),
        c('latex \\sigma_0(n)', 'own', 'eq', L(f'\\sigma_0({n})', 'the number of divisors'), Val(sp.divisor_count(n))),
        c('near: \\tau(n) with no context', 'near', 'eq', L(f'\\tau({n})'), Readings(sp.divisor_count(n), f'Ramanujan tau({n})', why='the divisor count or Ramanujan tau')),
    ]


@gen('B.5')
def _b5(r):
    n = r.randint(2, 3000)
    return [
        c('latex \\varphi(n)', 'own', 'eq', L(f'\\varphi({n})'), Val(sp.totient(n)), backend=('numbers.totient', (n,))),
        c('latex \\phi(n), totient named', 'own', 'eq', L(f'\\phi({n})', "Euler's totient"), Val(sp.totient(n))),
        c('latex bare \\phi(n)', 'own', 'eq', L(f'\\phi({n})'), Val(sp.totient(n)), refused_by_plan=True),
        c('latex \\mu(n), Mobius named', 'own', 'eq', L(f'\\mu({n})', 'the Mobius function'), Val(sp.mobius(n)), backend=('numbers.moebius', (n,))),
        c('unicode φ(n)', 'own', 'eq', P(f'φ({n})', "Euler's totient"), Val(sp.totient(n))),
    ]


@gen('B.6')
def _b6(r):
    a, e, m = r.randint(2, 50), r.randint(2, 500), r.randint(3, 97)
    x = r.randint(100, 99999)
    sa, se = r.randint(2, 9), r.randint(2, 9)
    return [
        c('latex a^{e} \\bmod m', 'own', 'eq', L(f'{a}^{{{e}}} \\bmod {m}'), Val(pow(a, e, m)), backend=('numbers.powmod', (a, e, m))),
        c('plain a^e mod m', 'own', 'eq', P(f'{a}^{e} mod {m}'), Val(pow(a, e, m))),
        c('latex x \\bmod m', 'own', 'eq', L(f'{x} \\bmod {m}'), Val(x % m)),
        c('equiv: work mod m, a^e \\equiv', 'own', 'equiv', f'Work mod {m}.\n${sa}^{{{se}}} \\equiv', Residue(pow(sa, se, m), m)),
        c('equiv: work mod m, a large power \\equiv', 'own', 'equiv', f'Work mod {m}.\n${a}^{{{e}}} \\equiv', Residue(pow(a, e, m), m)),
        c('equiv: a^e \\equiv with \\pmod after', 'own', 'equiv', f'Modulo {m}: ${a}^{{{e}}} \\equiv', Residue(pow(a, e, m), m)),
        c('equiv: a product \\equiv', 'own', 'equiv', f'Work mod {m}.\n${a} \\cdot {x} \\equiv', Residue(a * x, m)),
        c('equiv: a negative number \\equiv', 'own', 'equiv', f'Work mod {m}.\n$-{x} \\equiv', Residue(-x, m)),
        c('near: plain x % m (modulo or percent)', 'near', 'eq', P(f'{x} % {m}'), Readings(x % m, F(x, 100) * m, why='% is modulo in code, percent in text')),
    ]


@gen('B.7')
def _b7(r):
    m = sp.prime(r.randint(3, 30))
    a = r.randint(2, m - 1)
    return [
        c('latex a^{-1} \\pmod{m}', 'own', 'eq', L(f'{a}^{{-1}} \\pmod{{{m}}}'), Residue(pow(a, -1, m), m), backend=('numbers.modinv', (a, m))),
        c('latex a^{-1} \\bmod m', 'own', 'eq', L(f'{a}^{{-1}} \\bmod {m}'), Residue(pow(a, -1, m), m)),
        c('plain modinv(a, m)', 'own', 'eq', P(f'modinv({a}, {m})'), Residue(pow(a, -1, m), m)),
        c('plain pow(a, -1, m)', 'own', 'eq', P(f'pow({a}, -1, {m})'), Residue(pow(a, -1, m), m)),
        c('near: a^{-1} mod m with gcd > 1', 'near', 'eq', L(f'{2 * a}^{{-1}} \\pmod{{{4 * m}}}'), NoValue('no inverse: not coprime')),
    ]


@gen('B.8')
def _b8(r):
    m = sp.prime(r.randint(3, 20))
    a, b = r.randint(2, m - 1), r.randint(1, m - 1)
    x = (b * pow(a, -1, m)) % m
    return [c('latex ax \\equiv b \\pmod m \\implies x', 'own', 'eq', L(f'{a}x \\equiv {b} \\pmod{{{m}}} \\implies x'), Residue(x, m),
              backend=('numbers.lincong', (a, b, m), lambda t: t[0]))]


@gen('B.9')
def _b9(r):
    m1, m2 = r.choice([(3, 5), (4, 7), (5, 9), (7, 11), (8, 9)])
    a1, a2 = r.randint(0, m1 - 1), r.randint(0, m2 - 1)
    x = next(t for t in range(m1 * m2) if t % m1 == a1 and t % m2 == a2)
    return [c('latex cases, x', 'own', 'eq', L(f'\\begin{{cases}} x \\equiv {a1} \\pmod{{{m1}}} \\\\ x \\equiv {a2} \\pmod{{{m2}}} \\end{{cases}} \\implies x'),
              Residue(x, m1 * m2), backend=('numbers.crt', ([a1, a2], [m1, m2]), lambda t: t[0]))]


@gen('B.10')
def _b10(r):
    n = r.randint(100, 10 ** 9)
    ds = sum(int(ch) for ch in str(n))
    return [
        c('words: the digit sum of n', 'own', 'eq', P(f'the digit sum of {n}'), Val(ds), backend=('numbers.digit_sum', (n,))),
        c('latex S(n), digit sum named', 'own', 'eq', L(f'S({n})', 'Let S(n) be the sum of the digits of n.'), Val(ds)),
        c('numbers: d1 + d2 + ...', 'numbers', 'eq', P(' + '.join(str(n))), Val(ds)),
    ]


@gen('B.11')
def _b11(r):
    n, p = r.randint(10, 300), r.choice([2, 3, 5, 7])
    v, t = 0, p
    while t <= n:
        v += n // t
        t *= p
    terms = []
    t = p
    while t <= n:
        terms.append(f'\\lfloor {n}/{t} \\rfloor')
        t *= p
    m = r.randint(2, 10 ** 6)
    vm = 0
    while m % (p ** (vm + 1)) == 0:
        vm += 1
    return [
        c('latex \\nu_p(n!)', 'own', 'eq', L(f'\\nu_{{{p}}}({n}!)'), Val(v)),
        c('latex v_p(m)', 'own', 'eq', L(f'v_{{{p}}}({m})', f'the exponent of {p} in m'), Val(vm), backend=('numbers.valuation', (m, p))),
        c('numbers: Legendre sum', 'numbers', 'eq', L(' + '.join(terms)), Val(v)),
    ]


@gen('B.12')
def _b12(r):
    a, b = r.randint(2, 12), r.randint(2, 12)
    while math.gcd(a, b) != 1:
        b += 1
    cc = r.randint(1, 50)

    def ok(t):
        return isinstance(t, tuple) and len(t) == 2 and all(x.is_integer for x in t) and a * t[0] + b * t[1] == cc
    return [c('latex ax + by = c \\implies (x, y)', 'own', 'eq', L(f'{a}x + {b}y = {cc} \\implies (x, y)'), Pred(ok, f'{a}x+{b}y={cc}'),
              backend=('numbers.lin_diophantine', (a, b, cc), lambda t: (t[0], t[1])))]


@gen('B.13')
def _b13(r):
    d = r.choice([7, 13, 17, 19, 23, 29])
    k = r.randint(10, 500)
    digit = (10 ** k // d) % 10
    return [c('words: the k-th digit of 1/d', 'own', 'eq', P('d', f'The {k}th digit after the decimal point of 1/{d}:'), Val(digit),
              backend=('numbers.decimal_digit', (f'1/{d}', k)))]


@gen('B.14')
def _b14(r):
    d = r.choice([2, 3, 5, 6, 7, 8, 10, 11, 12])
    y = 1
    while math.isqrt(d * y * y + 1) ** 2 != d * y * y + 1:
        y += 1
    x = math.isqrt(d * y * y + 1)
    return [c('latex the fundamental solution (x, y)', 'own', 'eq', L('(x, y)', f'The fundamental solution of $x^2 - {d}y^2 = 1$:'), Tup(x, y),
              backend=('numbers.pell', (d,)))]


@gen('B.15')
def _b15(r):
    p = sp.prime(r.randint(3, 25))
    a = r.randint(2, p - 1)
    leg = 1 if pow(a, (p - 1) // 2, p) == 1 else -1
    a5 = r.randint(1, 4)
    order = next(k for k in range(1, p) if pow(a, k, p) == 1)
    return [
        c('latex \\left(\\frac{a}{p}\\right), Legendre named', 'own', 'eq', L(f'\\left(\\frac{{{a}}}{{{p}}}\\right)', 'The Legendre symbol'), Val(leg),
          backend=('numbers.legendre', (a, p))),
        c('latex \\left(\\frac{a}{5}\\right), Legendre named (a terminating fraction)', 'own', 'eq',
          L(f'\\left(\\frac{{{a5}}}{{5}}\\right)', 'The Legendre symbol'), Val(1 if a5 in (1, 4) else -1), backend=('numbers.legendre', (a5, 5))),
        c('latex \\operatorname{ord}_p(a)', 'own', 'eq', L(f'\\operatorname{{ord}}_{{{p}}}({a})'), Val(order), backend=('numbers.order', (a, p))),
        c('near: Legendre symbol read as a fraction', 'near', 'eq', L(f'\\left(\\frac{{{a}}}{{{p}}}\\right)', f'By quadratic reciprocity, the Legendre symbol'),
          Readings(leg, F(a, p), why='the Legendre symbol, not the fraction')),
    ]


@gen('B.16')
def _b16(r):
    a0, a1, a2 = r.randint(0, 5), r.randint(1, 6), r.randint(1, 6)
    v = a0 + 1 / (a1 + F(1, a2))
    return [
        c('latex [a0; a1, a2]', 'own', 'eq', L(f'[{a0}; {a1}, {a2}]', 'The continued fraction'), Val(v), backend=('numbers.cf_value', ([a0, a1, a2],))),
        c('latex \\cfrac', 'own', 'eq', L(f'{a0} + \\cfrac{{1}}{{{a1} + \\cfrac{{1}}{{{a2}}}}}'), Val(v)),
        c('numbers: nested \\frac', 'numbers', 'eq', L(f'{a0} + \\frac{{1}}{{{a1} + \\frac{{1}}{{{a2}}}}}'), Val(v)),
    ]


@gen('B.17')
def _b17(r):
    d, q = r.randint(2, 99), r.randint(2, 999)
    rem = r.randint(0, d - 1)
    return [
        c('claim: N = d x q + r', 'own', 'none', P(f'{d * q + rem} = {d} * {q} + {rem}'), Truth(True)),
        c('numbers: d x q + r', 'numbers', 'eq', L(f'{d} \\times {q} + {rem}'), Val(d * q + rem)),
    ]


# ---------------- C. Algebra: expressions

x_ = sp.Symbol('x')
y_ = sp.Symbol('y')
n_ = sp.Symbol('n')


@gen('C.1')
def _c1(r):
    a, b = r.randint(-9, 9), r.randint(-9, 9)
    return [
        c('latex (x+a)(x+b)', 'own', 'eq', L(f'(x+{a})(x+{b})'.replace('+-', '-')), Form((x_ + a) * (x_ + b)), backend=('symbolic.expand', (f'(x+{a})*(x+{b})',))),
        c('plain (x+a)*(x+b)', 'own', 'eq', P(f'(x+{a})*(x+{b})'.replace('+-', '-')), Form((x_ + a) * (x_ + b))),
    ]


@gen('C.2')
def _c2(r):
    a, b = r.randint(-9, 9), r.randint(-9, 9)
    s, p = -(a + b), a * b
    poly = f'x^2 {"+" if s >= 0 else "-"} {abs(s)}x {"+" if p >= 0 else "-"} {abs(p)}'
    return [c('latex x^2 + sx + p', 'own', 'eq', L(poly), Form((x_ - a) * (x_ - b)))]


@gen('C.3')
def _c3(r):
    a = r.randint(1, 9)
    return [c('latex \\frac{x^2-a^2}{x-a}', 'own', 'eq', L(f'\\frac{{x^2-{a * a}}}{{x-{a}}}'), Form(x_ + a))]


@gen('C.4')
def _c4(r):
    v, a, b = r.randint(-9, 9), r.randint(1, 9), r.randint(-20, 20)
    return [
        c('latex x bound, then x^2 + a x + b', 'own', 'eq', L(f'x^2 + {a}x + {par(b)}', f'We found $x = {v}$.'), Val(v * v + a * v + b)),
        c('numbers: substituted', 'numbers', 'eq', L(f'{par(v)}^2 + {a} \\cdot {par(v)} + {par(b)}'), Val(v * v + a * v + b)),
        c('near: x never bound', 'near', 'eq', L(f'x^2 + {a}x + {par(b)}'), NoValue('x is free')),
    ]


@gen('C.5')
def _c5(r):
    a = r.randint(1, 9)
    return [c('claim: identity', 'own', 'none', L(f'(x+{a})^2 = x^2 + {2 * a}x + {a * a}'), Truth(True))]


@gen('C.6')
def _c6(r):
    rr, h = r.randint(2, 15), r.randint(2, 15)
    a, b = r.randint(2, 12), r.randint(2, 12)
    while a == b:
        b += 1
    return [
        c('latex \\pi \\cdot r^2', 'own', 'eq', L(f'\\pi \\cdot {rr}^2'), Val(sp.pi * rr ** 2)),
        c('latex 2\\pi \\cdot r', 'own', 'eq', L(f'2\\pi \\cdot {rr}'), Val(2 * sp.pi * rr)),
        c('latex \\pi^2', 'own', 'eq', L(f'\\pi^2 + {rr}'), Val(sp.pi ** 2 + rr), refused_by_plan=True),
        c('latex \\pi (r)^2', 'own', 'eq', L(f'\\pi ({rr})^2'), Val(sp.pi * rr ** 2), refused_by_plan=True),
        c('latex \\pi\\cdot a^2-\\pi\\cdot b^2 no spaces', 'own', 'eq', L(f'\\pi\\cdot {a}^2-\\pi\\cdot {b}^2'), Val(sp.pi * (a * a - b * b)), refused_by_plan=True),
        c('latex \\pi \\cdot a^2 - \\pi \\cdot b^2 spaced', 'own', 'eq', L(f'\\pi \\cdot {a}^2 - \\pi \\cdot {b}^2'), Val(sp.pi * (a * a - b * b))),
        c('latex \\pi r^2 h with numbers', 'own', 'eq', L(f'\\pi \\cdot {rr}^2 \\cdot {h}'), Val(sp.pi * rr * rr * h)),
        c('unicode π', 'own', 'eq', P(f'π * {rr}^2'), Val(sp.pi * rr ** 2)),
    ]


@gen('C.7')
def _c7(r):
    k, a = r.randint(2, 9), r.randint(2, 9)
    return [
        c('latex \\ln e^k', 'own', 'eq', L(f'\\ln e^{{{k}}}'), Val(k)),
        c('latex e^{\\ln a}', 'own', 'eq', L(f'e^{{\\ln {a}}}'), Val(a)),
        c('latex e^k (no rational value)', 'own', 'eq', L(f'e^{{{k}}}'), Val(sp.E ** k)),
        c('near: e as a variable (a sum)', 'near', 'eq', L(f'e + {k}', 'Let e be the number of edges.'), NoValue('e is a variable here')),
    ]


# ---------------- D. Equations, inequalities, systems

@gen('D.1')
def _d1(r):
    a, x0, b = r.randint(2, 12), r.randint(-20, 20), r.randint(-30, 30)
    cc = a * x0 + b
    eq = f'{a}x {"+" if b >= 0 else "-"} {abs(b)} = {cc}'
    return [
        c('latex ax + b = c \\implies x', 'own', 'eq', L(f'{eq} \\implies x'), Val(x0), backend=('symbolic.solve', (eq.replace('x', '*x'), 'x'), lambda t: t[0])),
        c('plain ax + b = c, so x', 'own', 'eq', P(f'{eq}, so x'), Val(x0)),
        c('numbers: (c - b) / a', 'numbers', 'eq', L(f'\\frac{{{cc} - {par(b)}}}{{{a}}}'), Val(x0)),
    ]


@gen('D.2')
def _d2(r):
    a = r.choice([1, 1, 2, 3])
    b, cc = r.randint(-12, 12), r.randint(-20, 20)
    while b * b - 4 * a * cc < 0:
        cc -= 3
    disc = b * b - 4 * a * cc
    r1 = (-b + sp.sqrt(disc)) / (2 * a)
    r2 = (-b - sp.sqrt(disc)) / (2 * a)
    return [
        c('latex \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}', 'own', 'eq', L(f'x = \\frac{{{-b} \\pm \\sqrt{{{b * b}-{4 * a * cc}}}}}{{{2 * a}}}'.replace('--', '+')), PM(r1, r2)),
        c('unicode ±', 'own', 'eq', P(f'x = ({-b} ± sqrt({disc}))/{2 * a}'), PM(r1, r2)),
        c('near: \\pm with a negative discriminant', 'near', 'eq', L(f'x = \\frac{{{-b} \\pm \\sqrt{{-{disc + 3}}}}}{{{2 * a}}}'), NoValue('no real roots')),
    ]


@gen('D.3')
def _d3(r):
    a, b = r.randint(-9, 9), r.randint(-9, 9)
    s, p = -(a + b), a * b
    poly = f'x^2 {"+" if s >= 0 else "-"} {abs(s)}x {"+" if p >= 0 else "-"} {abs(p)}'
    return [c('latex x^2 + sx + p = 0 \\implies x', 'own', 'eq', L(f'{poly} = 0 \\implies x'),
              Pred(lambda v: v in (a, b), f'x in {{{a}, {b}}}', single=(a == b)), backend=('algebra.quadratic_roots', (1, s, p), lambda t: [z[0] for z in t]))]


@gen('D.4')
def _d4(r):
    a, b, cc = r.randint(1, 5), r.randint(-12, 12), r.randint(-12, 12)
    disc = b * b - 4 * a * cc
    return [
        c('latex \\Delta, discriminant named', 'own', 'eq', L('\\Delta', f'The discriminant of ${a}x^2 + {par(b)}x + {par(cc)}$ is'), Val(disc),
          backend=('algebra.discriminant', ([a, b, cc],))),
        c('numbers: b^2 - 4ac', 'numbers', 'eq', L(f'({b})^2 - 4 \\cdot {a} \\cdot {par(cc)}'), Val(disc)),
    ]


@gen('D.5')
def _d5(r):
    roots = [r.randint(-5, 5) for _ in range(3)]
    coeffs = sp.Poly(sp.prod([x_ - t for t in roots]), x_).all_coeffs()
    poly = sp.latex(sp.Poly(coeffs, x_).as_expr())
    return [c('latex cubic = 0 \\implies x', 'own', 'eq', L(f'{poly} = 0 \\implies x'), Pred(lambda v: v in roots, f'x in {set(roots)}', single=len(set(roots)) == 1))]


@gen('D.6')
def _d6(r):
    t = r.randint(1, 9)
    e = r.randint(2, 7)
    b = r.choice([2, 3, 5])
    a = r.randint(-9, 9)
    k = r.randint(1, 9)
    return [
        c('latex \\sqrt{x+c} = x \\implies x', 'own', 'eq', L(f'\\sqrt{{x+{t * t - t}}} = x \\implies x'), Val(t)),
        c('latex |x - a| = k \\implies x', 'own', 'eq', L(f'|x - {par(a)}| = {k} \\implies x'), Pred(lambda v: v in (a - k, a + k), f'x in {{{a - k}, {a + k}}}')),
        c('latex b^x = n \\implies x', 'own', 'eq', L(f'{b}^x = {b ** e} \\implies x'), Val(e)),
    ]


@gen('D.7')
def _d7(r):
    return [c('latex \\sin x = 1/2 \\implies x', 'own', 'eq', L('\\sin x = \\frac{1}{2} \\implies x'),
              Pred(lambda v: abs(sp.N(sp.sin(v)) - 0.5) < 1e-12, 'sin x = 1/2'))]


@gen('D.8')
def _d8(r):
    xv, yv = r.randint(-9, 9), r.randint(-9, 9)
    a, b, cc, d = r.randint(1, 5), r.randint(1, 5), r.randint(1, 5), -r.randint(1, 5)
    return [c('latex system \\implies (x, y)', 'own', 'eq',
              L(f'\\begin{{cases}} {a}x + {b}y = {a * xv + b * yv} \\\\ {cc}x - {-d}y = {cc * xv + d * yv} \\end{{cases}} \\implies (x, y)'), Tup(xv, yv))]


@gen('D.9')
def _d9(r):
    p, q = r.randint(1, 9), r.randint(1, 9)
    return [c('latex x + y = s, xy = p \\implies x', 'own', 'eq', L(f'x + y = {p + q}, \\; xy = {p * q} \\implies x'), Pred(lambda v: v in (p, q), f'x in {{{p}, {q}}}'))]


@gen('D.10')
def _d10(r):
    a, b, v = r.randint(-9, 9), r.randint(-9, 9), r.randint(-9, 9)
    s, p = -(a + b), a * b
    return [
        c('claim: candidate put back', 'own', 'none', L(f'{par(v)}^2 + {par(s)} \\cdot {par(v)} + {par(p)} = 0'), Truth(v in (a, b))),
        c('numbers: substituted', 'numbers', 'eq', L(f'{par(v)}^2 + {par(s)} \\cdot {par(v)} + {par(p)}'), Val(v * v + s * v + p)),
    ]


@gen('D.11')
def _d11(r):
    a, b = sorted([r.randint(-9, 9), r.randint(-9, 9)])
    return [c('latex (x-a)(x-b) < 0 \\implies x \\in', 'own', 'none', L(f'(x - {par(a)})(x - {par(b)}) < 0 \\implies x \\in'), NoValue('an interval'))]


@gen('D.12')
def _d12(r):
    k = r.randint(1, 9) ** 2
    return [c('latex \\min_{x>0} (x + k/x)', 'own', 'eq', L(f'\\min_{{x>0}} \\left(x + \\frac{{{k}}}{{x}}\\right)'), Val(2 * math.isqrt(k)))]


# ---------------- E. Polynomials

@gen('E.1')
def _e1(r):
    a, b, v = r.randint(-9, 9), r.randint(-20, 20), r.randint(-9, 9)
    return [
        c('latex p(x) defined, p(v)', 'own', 'eq', L(f'p({v})', f'Let $p(x) = x^2 + {par(a)}x + {par(b)}$.'), Val(v * v + a * v + b), backend=('algebra.poly_eval', ([1, a, b], v))),
        c('numbers: substituted', 'numbers', 'eq', L(f'({v})^2 + {par(a)} \\cdot ({v}) + {par(b)}'), Val(v * v + a * v + b)),
    ]


@gen('E.2')
def _e2(r):
    a = r.randint(1, 5)
    return [c('latex (x^3 - a^3) \\div (x - a)', 'own', 'eq', L(f'(x^3 - {a ** 3}) \\div (x - {a})'), Form(x_ ** 2 + a * x_ + a * a))]


@gen('E.3')
def _e3(r):
    roots = [r.randint(-6, 6) for _ in range(3)]
    co = sp.Poly(sp.prod([x_ - t for t in roots]), x_).all_coeffs()
    return [
        c('latex r_1 + r_2 + r_3, polynomial named', 'own', 'eq', L('r_1 + r_2 + r_3', f'Let $r_1, r_2, r_3$ be the roots of ${sp.latex(sp.Poly(co, x_).as_expr())}$.'),
          Val(sum(roots)), backend=('algebra.vieta', ([int(t) for t in co],), lambda t: t[0])),
        c('numbers: -b/a', 'numbers', 'eq', L(f'-\\frac{{{co[1]}}}{{{co[0]}}}'), Val(sum(roots))),
    ]


@gen('E.4')
def _e4(r):
    a = r.randint(1, 6)
    return [c('latex \\gcd of two polynomials', 'own', 'eq', L(f'\\gcd(x^2 - {a * a}, x^2 - {2 * a}x + {a * a})'), Form(x_ - a, unit=True))]


@gen('E.5')
def _e5(r):
    a, b, cc = r.randint(-3, 3), r.randint(-5, 5), r.randint(-5, 5)
    pts = [(t, a * t * t + b * t + cc) for t in (0, 1, 2)]
    return [c('latex the polynomial through three points', 'own', 'eq', L('p(x)', 'The quadratic through ' + ', '.join(f'$({u}, {w})$' for u, w in pts) + ' is'),
              Form(a * x_ ** 2 + b * x_ + cc))]


@gen('E.6')
def _e6(r):
    p = r.choice([2, 3, 5])
    return [c('latex (x+1)^p over F_p', 'own', 'eq', L(f'(x+1)^{{{p}}} \\pmod{{{p}}}'), Form(x_ ** p + 1))]


# ---------------- F. Functions

@gen('F.1')
def _f1(r):
    a, b, v = r.randint(2, 9), r.randint(-9, 9), r.randint(-9, 9)
    return [
        c('latex f(y) = ay + b, f(v)', 'own', 'eq', L(f'f({v})', f'Let $f(y) = {a}y + {par(b)}$.'), Val(a * v + b)),
        c('plain f(x) = x^2, f(v)', 'own', 'eq', P(f'f({v})', 'f(x) = x^2'), Val(v * v)),
        c('numbers: substituted', 'numbers', 'eq', L(f'{a} \\cdot ({v}) + {par(b)}'), Val(a * v + b)),
    ]


@gen('F.2')
def _f2(r):
    a, b = r.randint(1, 9), r.randint(1, 9)
    return [c('latex f(g(x))', 'own', 'eq', L('f(g(x))', f'Let $f(x) = x^2 + {a}$ and $g(x) = x + {b}$.'), Form((x_ + b) ** 2 + a))]


@gen('F.3')
def _f3(r):
    a, b = r.randint(2, 9), r.randint(1, 9)
    return [c('latex f^{-1}(x)', 'own', 'eq', L('f^{-1}(x)', f'Let $f(x) = {a}x + {b}$.'), Form((x_ - b) / a))]


@gen('F.4')
def _f4(r):
    a = r.randint(1, 9)
    return [c('latex domain of \\sqrt{x-a}', 'own', 'none', L(f'\\text{{dom}}(\\sqrt{{x-{a}}})'), NoValue('an interval'))]


@gen('F.5')
def _f5(r):
    v = r.randint(-9, 9)
    val = v * v if v < 0 else 2 * v + 1
    return [c('latex piecewise f(v)', 'own', 'eq', L(f'f({v})', 'Let $f(x) = \\begin{cases} x^2 & x < 0 \\\\ 2x + 1 & x \\ge 0 \\end{cases}$.'), Val(val))]


@gen('F.6')
def _f6(r):
    a = r.randint(1, 9)
    return [c('latex the zeros of x^2 - a^2: x', 'own', 'eq', L('x', f'The zeros of $f(x) = x^2 - {a * a}$ are'), Pred(lambda v: v in (a, -a), f'x = +-{a}'))]


@gen('F.7')
def _f7(r):
    a, b, cc = r.randint(1, 5), r.randint(-20, 20), r.randint(-9, 9)
    return [
        c('latex the vertex x of y = ax^2 + bx + c', 'own', 'eq', L('x', f'The vertex of $y = {a}x^2 + {par(b)}x + {par(cc)}$ is at'), Val(F(-b, 2 * a))),
        c('numbers: -b/(2a)', 'numbers', 'eq', L(f'-\\frac{{{b}}}{{2 \\cdot {a}}}'), Val(F(-b, 2 * a))),
    ]


# ---------------- G. Sequences and series

@gen('G.1')
def _g1(r):
    lo, hi = r.randint(0, 3), r.randint(5, 30)
    p = r.choice([1, 2, 3])
    b = r.choice([2, 3])
    m = r.randint(3, 8)
    return [
        c('latex \\sum_{k=lo}^{hi} k^p', 'own', 'eq', L(f'\\sum_{{k={lo}}}^{{{hi}}} k^{p}'), Val(sum(k ** p for k in range(lo, hi + 1)))),
        c('latex \\sum b^k', 'own', 'eq', L(f'\\sum_{{k=0}}^{{{m}}} {b}^k'), Val(sum(b ** k for k in range(m + 1)))),
        c('latex \\prod_{k=1}^{m} k', 'own', 'eq', L(f'\\prod_{{k=1}}^{{{m}}} k'), Val(math.factorial(m))),
        c('latex telescoping \\sum \\frac{1}{k(k+1)}', 'own', 'eq', L(f'\\sum_{{k=1}}^{{{hi}}} \\frac{{1}}{{k(k+1)}}'), Val(F(hi, hi + 1))),
        c('latex \\sum with i as index', 'own', 'eq', L(f'\\sum_{{i=1}}^{{{hi}}} i'), Val(hi * (hi + 1) // 2)),
        c('numbers: 1 + 2 + ... written out', 'numbers', 'eq', P(' + '.join(str(k) for k in range(1, m + 1))), Val(m * (m + 1) // 2)),
    ]


@gen('G.2')
def _g2(r):
    a1, d, n = r.randint(-9, 20), r.randint(-5, 9), r.randint(5, 40)
    g0, q, m = r.randint(1, 9), r.choice([2, 3]), r.randint(3, 9)
    return [
        c('latex a_n, arithmetic sequence defined', 'own', 'eq', L(f'a_{{{n}}}', f'An arithmetic sequence has $a_1 = {a1}$ and common difference ${d}$.'), Val(a1 + (n - 1) * d)),
        c('numbers: a_1 + (n-1)d', 'numbers', 'eq', L(f'{a1} + ({n}-1) \\cdot {par(d)}'), Val(a1 + (n - 1) * d)),
        c('numbers: g q^m', 'numbers', 'eq', L(f'{g0} \\cdot {q}^{{{m}}}'), Val(g0 * q ** m)),
        c('numbers: n(a_1 + a_n)/2', 'numbers', 'eq', L(f'\\frac{{{n}({a1} + {a1 + (n - 1) * d})}}{{2}}'), Val(F(n * (2 * a1 + (n - 1) * d), 2))),
    ]


@gen('G.3')
def _g3(r):
    p, q = r.randint(1, 4), r.randint(5, 9)
    a = r.randint(1, 9)
    return [
        c('latex \\sum_{k=0}^{\\infty} a(p/q)^k', 'own', 'eq', L(f'\\sum_{{k=0}}^{{\\infty}} {a}\\left(\\frac{{{p}}}{{{q}}}\\right)^k'), Val(a / (1 - F(p, q))),
          backend=('symbolic.sum_closed', (f'{a}*({p}/{q})^k', 'k', 0, 'oo'))),
        c('latex telescoping to infinity', 'own', 'eq', L('\\sum_{n=1}^{\\infty} \\frac{1}{n(n+1)}'), Val(1)),
        c('numbers: a / (1 - p/q)', 'numbers', 'eq', L(f'\\frac{{{a}}}{{1 - \\frac{{{p}}}{{{q}}}}}'), Val(a / (1 - F(p, q)))),
    ]


@gen('G.4')
def _g4(r):
    p = r.choice([1, 2])
    return [c('latex \\sum_{k=1}^{n} k^p', 'own', 'eq', L(f'\\sum_{{k=1}}^{{n}} k^{p}'), Form(sp.summation(sp.Symbol('k') ** p, (sp.Symbol('k'), 1, n_))))]


def _fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


@gen('G.5')
def _g5(r):
    n = r.randint(3, 40)
    luc = 2 * _fib(n + 1) - _fib(n)
    return [
        c('latex F_{n}, Fibonacci named', 'own', 'eq', L(f'F_{{{n}}}', 'the Fibonacci numbers, $F_1 = F_2 = 1$'), Val(_fib(n)), refused_by_plan=True,
          backend=('numbers.fibonacci', (n,))),
        c('plain fibonacci(n)', 'own', 'eq', P(f'fibonacci({n})'), Val(_fib(n))),
        c('plain lucas(n)', 'own', 'eq', P(f'lucas({n})'), Val(luc), backend=('numbers.lucas', (n,))),
        c('latex L_{n}, Lucas named', 'own', 'eq', L(f'L_{{{n}}}', 'the Lucas numbers, $L_0 = 2, L_1 = 1$'), Val(luc)),
    ]


@gen('G.6')
def _g6(r):
    a0, a1, c1, c2, n = r.randint(0, 3), r.randint(1, 3), r.randint(1, 3), r.randint(1, 3), r.randint(5, 20)
    seq = [a0, a1]
    while len(seq) <= n:
        seq.append(c1 * seq[-1] + c2 * seq[-2])
    return [c('latex a_n by a recurrence', 'own', 'eq', L(f'a_{{{n}}}', f'Let $a_0 = {a0}$, $a_1 = {a1}$ and $a_{{n}} = {c1}a_{{n-1}} + {c2}a_{{n-2}}$.'), Val(seq[n]),
              backend=('algebra.recurrence_nth', ([c1, c2], [a0, a1], n)))]


@gen('G.7')
def _g7(r):
    a, d = r.randint(1, 9), r.randint(2, 9)
    terms = [a + d * k for k in range(5)]
    return [c('latex the next term of a list', 'own', 'eq', L('a_6', ', '.join(map(str, terms)) + ', \\ldots'), Val(a + 5 * d))]


# ---------------- H. Counting

@gen('H.1')
def _h1(r):
    n = r.randint(4, 40)
    k = r.randint(1, n - 1)
    v = math.comb(n, k)
    return [
        c('latex \\binom{n}{k}', 'own', 'eq', L(f'\\binom{{{n}}}{{{k}}}'), Val(v), backend=('numbers.binomial', (n, k))),
        c('latex \\dbinom', 'own', 'eq', L(f'\\dbinom{{{n}}}{{{k}}}'), Val(v)),
        c('latex {n \\choose k}', 'own', 'eq', L(f'{{{n} \\choose {k}}}'), Val(v), refused_by_plan=True),
        c('latex C(n, k), choosing named', 'own', 'eq', L(f'C({n}, {k})', f'choose {k} of {n}'), Val(v)),
        c('plain comb(n, k)', 'own', 'eq', P(f'comb({n}, {k})'), Val(v)),
        c('latex \\binom{n}{0} and k > n', 'own', 'eq', L(f'\\binom{{{n}}}{{0}} + \\binom{{{k}}}{{{n}}}'), Val(1 + (1 if k == n else 0))),
        c('latex \\binom \\cdot power', 'own', 'eq', L(f'\\binom{{{n}}}{{{k}}} \\cdot 2^{{{k}}}'), Val(v * 2 ** k)),
        c('latex _{n}C_{k}', 'own', 'eq', L(f'_{{{n}}}C_{{{k}}}'), Val(v), refused_by_plan=True),
        c('latex ^{n}C_{k}', 'own', 'eq', L(f'^{{{n}}}C_{{{k}}}'), Val(v)),
        c('numbers: n!/(k!(n-k)!)', 'numbers', 'eq', L(f'\\frac{{{n}!}}{{{k}!\\,{n - k}!}}'), Val(v)),
    ]


@gen('H.2')
def _h2(r):
    n = r.randint(4, 20)
    k = r.randint(1, n - 1)
    v = math.perm(n, k)
    return [
        c('latex \\frac{n!}{(n-k)!}', 'own', 'eq', L(f'\\frac{{{n}!}}{{{n - k}!}}'), Val(v)),
        c('latex P(n, k), permutations named', 'own', 'eq', L(f'P({n}, {k})', 'arrangements, permutations'), Val(v), backend=('numbers.falling_factorial', (n, k))),
        c('plain perm(n, k)', 'own', 'eq', P(f'perm({n}, {k})'), Val(v)),
        c('latex _{n}P_{k}', 'own', 'eq', L(f'_{{{n}}}P_{{{k}}}'), Val(v)),
    ]


@gen('H.3')
def _h3(r):
    ks = [r.randint(1, 5) for _ in range(r.randint(2, 4))]
    n = sum(ks)
    v = math.factorial(n)
    for k in ks:
        v //= math.factorial(k)
    return [
        c('latex \\frac{n!}{k1! k2! ...}', 'own', 'eq', L(f'\\frac{{{n}!}}{{' + '\\,'.join(f'{k}!' for k in ks) + '}'), Val(v), backend=('numbers.multinomial', tuple(ks))),
        c('latex \\binom{n}{k1, k2, ...}', 'own', 'eq', L(f'\\binom{{{n}}}{{' + ', '.join(map(str, ks)) + '}'), Val(v)),
    ]


@gen('H.4')
def _h4(r):
    n = r.randint(3, 12)
    k = r.randint(1, n)
    return [
        c('plain catalan(n)', 'own', 'eq', P(f'catalan({n})'), Val(sp.catalan(n)), backend=('counting.catalan', (n,))),
        c('latex C_n, Catalan named', 'own', 'eq', L(f'C_{{{n}}}', 'the Catalan numbers'), Val(sp.catalan(n)), refused_by_plan=True),
        c('latex S(n, k), Stirling named', 'own', 'eq', L(f'S({n}, {k})', 'Stirling numbers of the second kind'), Val(sp.functions.combinatorial.numbers.stirling(n, k)),
          refused_by_plan=True, backend=('numbers.stirling2', (n, k))),
        c('latex !n, derangements named', 'own', 'eq', L(f'!{n}', 'derangements'), Val(sp.subfactorial(n)), refused_by_plan=True,
          backend=('counting.derangements', (n,))),
        c('plain derangements(n)', 'own', 'eq', P(f'derangements({n})'), Val(sp.subfactorial(n))),
        c('plain bell(n)', 'own', 'eq', P(f'bell({n})'), Val(sp.bell(n)), backend=('numbers.bell', (n,))),
        c('latex B_n, Bell named', 'own', 'eq', L(f'B_{{{n}}}', 'the Bell numbers'), Val(sp.bell(n))),
        c('near: C_n with no context (a constant)', 'near', 'eq', L(f'C_{{{n}}} + 1'), NoValue('C_n names a constant here')),
    ]


@gen('H.5')
def _h5(r):
    n, k = r.randint(3, 20), r.randint(2, 6)
    v = math.comb(n + k - 1, k - 1)
    return [
        c('words: solutions in non-negative integers', 'own', 'eq', P('N', f'The number of non-negative integer solutions of x_1 + ... + x_{k} = {n}:'), Val(v),
          backend=('counting.stars_and_bars', (n, k))),
        c('numbers: \\binom{n+k-1}{k-1}', 'numbers', 'eq', L(f'\\binom{{{n + k - 1}}}{{{k - 1}}}'), Val(v)),
    ]


@gen('H.6')
def _h6(r):
    n, m = r.randint(5, 20), r.choice([2, 3, 4, 5])
    v = sum(1 for a in range(1, n + 1) for b in range(a + 1, n + 1) if (a + b) % m == 0)
    return [c('latex \\#\\{(a,b): ...\\}', 'own', 'eq', L(f'\\#\\{{(a, b) : 1 \\le a < b \\le {n},\\ {m} \\mid a + b\\}}'), Val(v))]


@gen('H.7')
def _h7(r):
    n = r.randint(3, 8)
    return [c('latex \\tau(K_n), spanning trees named', 'own', 'eq', L(f'\\tau(K_{{{n}}})', 'the number of spanning trees'), Val(n ** (n - 2)),
              backend=('counting.spanning_trees', (n, [(i, j) for i in range(n) for j in range(i + 1, n)])))]


# ---------------- I. Probability

@gen('I.1')
def _i1(r):
    n = r.randint(3, 8)
    k = r.randint(1, n - 1)
    p = F(r.randint(1, 9), 10)
    v = math.comb(n, k) * p ** k * (1 - p) ** (n - k)
    a, b, cc, d = r.randint(1, 5), r.randint(6, 9), r.randint(1, 5), r.randint(6, 9)
    return [
        c('latex \\binom{n}{k} \\cdot (p)^k \\cdot (q)^{n-k}', 'own', 'eq', L(f'\\binom{{{n}}}{{{k}}} \\cdot ({dec(p, 1)})^{{{k}}} \\cdot ({dec(1 - p, 1)})^{{{n - k}}}'), Val(v)),
        c('latex \\frac \\cdot \\frac', 'own', 'eq', L(f'\\frac{{{a}}}{{{b}}} \\cdot \\frac{{{cc}}}{{{d}}}'), Val(F(a, b) * F(cc, d))),
        c('brace-less \\frac a b product', 'own', 'eq', L(f'\\frac{a}{b} \\cdot \\frac{cc}{d}'), Val(F(a, b) * F(cc, d)), refused_by_plan=True),
        c('latex no sign: N (p)^k (q)^j', 'own', 'eq', L(f'{math.comb(n, k)} ({dec(p, 1)})^{{{k}}} ({dec(1 - p, 1)})^{{{n - k}}}'), Val(v), refused_by_plan=True),
    ]


@gen('I.2')
def _i2(r):
    a, b = F(r.randint(1, 9), 10), F(r.randint(1, 9), 10)
    return [c('latex P(A \\cap B), independent', 'own', 'eq', L('P(A \\cap B)', f'A and B are independent with $P(A) = {dec(a, 1)}$ and $P(B) = {dec(b, 1)}$.'), Val(a * b))]


@gen('I.3')
def _i3(r):
    n = r.randint(2, 10)
    k = r.randint(0, n)
    p = F(1, 2)
    v = math.comb(n, k) * p ** n
    return [
        c('latex P(X = k), X ~ Bin(n, 1/2)', 'own', 'eq', L(f'P(X = {k})', f'Let $X \\sim \\text{{Bin}}({n}, \\frac{{1}}{{2}})$.'), Val(v),
          backend=('search.binomial_pmf', (n, '1/2', k))),
        c('numbers: \\binom{n}{k} (1/2)^n', 'numbers', 'eq', L(f'\\binom{{{n}}}{{{k}}} \\left(\\frac{{1}}{{2}}\\right)^{{{n}}}'), Val(v)),
    ]


@gen('I.4')
def _i4(r):
    sides = r.choice([4, 6, 8, 12, 20])
    return [
        c('latex E[X], a fair die', 'own', 'eq', L('E[X]', f'X is the roll of a fair {sides}-sided die.'), Val(F(sides + 1, 2)), backend=('search.mean', (list(range(1, sides + 1)),))),
        c('numbers: weighted sum', 'numbers', 'eq', L(' + '.join(f'{k} \\cdot \\frac{{1}}{{{sides}}}' for k in range(1, min(sides, 6) + 1))),
          Val(sum(F(k, sides) for k in range(1, min(sides, 6) + 1)))),
    ]


@gen('I.5')
def _i5(r):
    pa, pba, pbna = F(r.randint(1, 9), 10), F(r.randint(1, 9), 10), F(r.randint(1, 9), 10)
    v = pa * pba / (pa * pba + (1 - pa) * pbna)
    return [
        c('latex P(A \\mid B), Bayes data given', 'own', 'eq', L('P(A \\mid B)', f'$P(A) = {dec(pa, 1)}$, $P(B \\mid A) = {dec(pba, 1)}$, $P(B \\mid A^c) = {dec(pbna, 1)}$.'), Val(v)),
        c('numbers: Bayes written out', 'numbers', 'eq',
          L(f'\\frac{{{dec(pa, 1)} \\cdot {dec(pba, 1)}}}{{{dec(pa, 1)} \\cdot {dec(pba, 1)} + {dec(1 - pa, 1)} \\cdot {dec(pbna, 1)}}}'), Val(v)),
    ]


@gen('I.6')
def _i6(r):
    i, N = r.randint(1, 5), r.randint(6, 12)
    return [c('words: fair ruin probability', 'own', 'eq', P('P', f'A fair gambler starts with {i} and stops at 0 or {N}. The probability of reaching {N} is'),
              Val(F(i, N)), backend=('counting.gamblers_ruin', (i, N, '1/2'), lambda t: t['win']))]


@gen('I.7')
def _i7(r):
    s = r.randint(2, 12)
    v = F(sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s), 36)
    return [c('latex P(sum = s), two dice', 'own', 'eq', L(f'P(\\text{{sum}} = {s})', 'Two fair dice are rolled.'), Val(v))]


# ---------------- J. Statistics

@gen('J.1')
def _j1(r):
    xs = [r.randint(0, 99) for _ in range(r.randint(3, 8))]
    v = F(sum(xs), len(xs))
    return [
        c('numbers: \\frac{sum}{n}', 'numbers', 'eq', L(f'\\frac{{{" + ".join(map(str, xs))}}}{{{len(xs)}}}'), Val(v)),
        c('plain mean(...)', 'own', 'eq', P(f'mean({", ".join(map(str, xs))})'), Val(v), backend=('search.mean', (xs,))),
        c('latex \\bar{x} with the list', 'own', 'eq', L('\\bar{x}', f'The data: {", ".join(map(str, xs))}.'), Val(v)),
    ]


@gen('J.2')
def _j2(r):
    xs = sorted(r.randint(0, 99) for _ in range(r.randint(3, 8)))
    m = len(xs)
    med = F(xs[m // 2]) if m % 2 else F(xs[m // 2 - 1] + xs[m // 2], 2)
    return [
        c('latex \\operatorname{median}(...)', 'own', 'eq', L(f'\\operatorname{{median}}({", ".join(map(str, xs))})'), Val(med), backend=('search.median', (xs,))),
        c('plain range = max - min', 'numbers', 'eq', P(f'{xs[-1]} - {xs[0]}'), Val(xs[-1] - xs[0])),
    ]


@gen('J.3')
def _j3(r):
    xs = [r.randint(0, 20) for _ in range(r.randint(3, 6))]
    mu = F(sum(xs), len(xs))
    pop = sum((t - mu) ** 2 for t in xs) / len(xs)
    smp = sum((t - mu) ** 2 for t in xs) / (len(xs) - 1)
    return [
        c('numbers: \\frac{sum of squares}{n}', 'numbers', 'eq', L(f'\\frac{{{" + ".join(frac_latex((t - mu) ** 2) for t in xs)}}}{{{len(xs)}}}'), Val(pop)),
        c('latex \\sigma^2, population variance named', 'own', 'eq', L('\\sigma^2', f'The data: {", ".join(map(str, xs))}. The population variance:'), Val(pop),
          backend=('search.variance', (xs,))),
        c('latex s^2, sample variance named', 'own', 'eq', L('s^2', f'The data: {", ".join(map(str, xs))}. The sample variance:'), Val(smp)),
        c('near: Var(list), population or sample', 'near', 'eq', L(f'\\operatorname{{Var}}({", ".join(map(str, xs))})'),
          Readings(pop, smp, why='population or sample variance') if pop != smp else Val(pop)),
    ]


@gen('J.4')
def _j4(r):
    xs = [1, 2, 3, 4, 5]
    ys = [r.randint(0, 20) for _ in xs]
    while len(set(ys)) == 1:
        ys[0] += 1
    mx, my = F(sum(xs), 5), F(sum(ys), 5)
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    sxx = sum((a - mx) ** 2 for a in xs)
    return [c('latex the slope of the regression line', 'own', 'eq', L('b', f'For x = {xs} and y = {ys}, the least-squares slope is'), Val(sxy / sxx))]


# ---------------- K. Plane geometry

@gen('K.1')
def _k1(r):
    b, h = r.randint(2, 30), r.randint(2, 30)
    m, n = r.randint(2, 6), r.randint(1, 5)
    while m <= n:
        m += 1
    a, bb, cc = m * m - n * n, 2 * m * n, m * m + n * n
    s = F(a + bb + cc, 2)
    return [
        c('numbers: \\frac{1}{2} \\cdot b \\cdot h', 'numbers', 'eq', L(f'\\frac{{1}}{{2}} \\cdot {b} \\cdot {h}'), Val(F(b * h, 2))),
        c('numbers: Heron', 'numbers', 'eq', L(f'\\sqrt{{{s} \\cdot {s - a} \\cdot {s - bb} \\cdot {s - cc}}}'), Val(sp.sqrt(S(s * (s - a) * (s - bb) * (s - cc))))),
        c('latex [ABC] with base and height', 'own', 'eq', L('[ABC]', f'Triangle ABC has base {b} and height {h}.'), Val(F(b * h, 2))),
    ]


@gen('K.2')
def _k2(r):
    a, b = r.randint(1, 30), r.randint(1, 30)
    return [
        c('numbers: \\sqrt{a^2 + b^2}', 'numbers', 'eq', L(f'\\sqrt{{{a}^2 + {b}^2}}'), Val(sp.sqrt(a * a + b * b))),
        c('plain sqrt(a^2 + b^2)', 'numbers', 'eq', P(f'sqrt({a}^2 + {b}^2)'), Val(sp.sqrt(a * a + b * b))),
        c('latex the hypotenuse c', 'own', 'eq', L('c', f'A right triangle has legs {a} and {b}. The hypotenuse is'), Val(sp.sqrt(a * a + b * b))),
    ]


@gen('K.3')
def _k3(r):
    n = r.randint(3, 20)
    a, b = r.randint(10, 80), r.randint(10, 80)
    return [
        c('numbers: \\frac{(n-2) \\cdot 180^\\circ}{n}', 'numbers', 'eq', L(f'\\frac{{({n}-2) \\cdot 180^\\circ}}{{{n}}}'), Val(F((n - 2) * 180, n))),
        c('numbers: 180 - a - b', 'numbers', 'eq', P(f'180 - {a} - {b}'), Val(180 - a - b)),
        c('latex the interior angle of a regular n-gon', 'own', 'eq', L('\\theta', f'Each interior angle of a regular {n}-gon is'), Val(F((n - 2) * 180, n))),
    ]


@gen('K.4')
def _k4(r):
    deg, rr = r.choice([30, 45, 60, 72, 90, 120]), r.randint(2, 12)
    return [
        c('numbers: \\frac{deg}{360} \\cdot \\pi \\cdot r^2', 'numbers', 'eq', L(f'\\frac{{{deg}}}{{360}} \\cdot \\pi \\cdot {rr}^2'), Val(sp.Rational(deg, 360) * sp.pi * rr * rr)),
        c('latex \\pi r^2 with r bound', 'own', 'eq', L('\\pi r^2', f'The radius is $r = {rr}$.'), Val(sp.pi * rr * rr)),
    ]


@gen('K.5')
def _k5(r):
    m, n = r.randint(2, 6), r.randint(1, 5)
    while m <= n:
        m += 1
    k = r.randint(1, 3)
    a, b, cc = k * (m * m - n * n), k * 2 * m * n, k * (m * m + n * n)
    inr = F(a + b - cc, 2)
    return [
        c('latex the inradius r of a right triangle', 'own', 'eq', L('r', f'A triangle has sides {a}, {b}, {cc}. Its inradius is'), Val(inr),
          backend=('geometry.inradius', ((0, 0), (a, 0), (0, b)))),
        c('numbers: \\frac{2 \\cdot area}{perimeter}', 'numbers', 'eq', L(f'\\frac{{2 \\cdot {F(a * b, 2)}}}{{{a} + {b} + {cc}}}'), Val(inr)),
    ]


@gen('K.6')
def _k6(r):
    rr, d = r.randint(1, 9), r.randint(10, 20)
    return [
        c('numbers: \\sqrt{d^2 - r^2}', 'numbers', 'eq', L(f'\\sqrt{{{d}^2 - {rr}^2}}'), Val(sp.sqrt(d * d - rr * rr))),
        c('latex the tangent length', 'own', 'eq', L('t', f'P is {d} from the centre of a circle of radius {rr}. The tangent from P has length'), Val(sp.sqrt(d * d - rr * rr)),
          backend=('geometry.tangent_length', ((d, 0), (0, 0), rr * rr))),
    ]


@gen('K.7')
def _k7(r):
    n = r.randint(4, 30)
    return [c('words: diagonals of a regular n-gon', 'own', 'eq', P('D', f'The number of diagonals of a {n}-gon:'), Val(n * (n - 3) // 2))]


@gen('K.8')
def _k8(r):
    a, b = r.randint(2, 12), r.randint(2, 12)
    return [c('words: lattice points on a segment', 'own', 'eq', P('N', f'The number of lattice points on the segment from (0, 0) to ({a}, {b}), ends included:'),
              Val(math.gcd(a, b) + 1))]


# ---------------- L. Coordinate geometry

@gen('L.1')
def _l1(r):
    x1, y1, x2, y2 = (r.randint(-9, 9) for _ in range(4))
    if (x1, y1) == (x2, y2):
        x2 += 1
    d = sp.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    return [
        c('numbers: \\sqrt{(dx)^2 + (dy)^2}', 'numbers', 'eq', L(f'\\sqrt{{({x2}-{par(x1)})^2 + ({y2}-{par(y1)})^2}}'), Val(d)),
        c('latex d((x1,y1),(x2,y2))', 'own', 'eq', L(f'd(({x1},{y1}),({x2},{y2}))'), Val(d), backend=('geometry.dist', ((x1, y1), (x2, y2)))),
        c('latex PQ with the points', 'own', 'eq', L('PQ', f'$P = ({x1}, {y1})$ and $Q = ({x2}, {y2})$.'), Val(d)),
    ]


@gen('L.2')
def _l2(r):
    x1, y1, x2, y2 = (r.randint(-9, 9) for _ in range(4))
    while x1 == x2:
        x2 += 1
    return [
        c('numbers: slope \\frac{dy}{dx}', 'numbers', 'eq', L(f'\\frac{{{y2}-{par(y1)}}}{{{x2}-{par(x1)}}}'), Val(F(y2 - y1, x2 - x1))),
        c('numbers: midpoint tuple', 'numbers', 'eq', L(f'\\left(\\frac{{{x1}+{par(x2)}}}{{2}}, \\frac{{{y1}+{par(y2)}}}{{2}}\\right)'), Tup(F(x1 + x2, 2), F(y1 + y2, 2)),
          backend=('geometry.midpoint', ((x1, y1), (x2, y2)))),
        c('latex the slope m of PQ', 'own', 'eq', L('m', f'The line through $({x1}, {y1})$ and $({x2}, {y2})$ has slope'), Val(F(y2 - y1, x2 - x1))),
    ]


@gen('L.3')
def _l3(r):
    x1, y1, x2, y2 = (r.randint(-9, 9) for _ in range(4))
    while x1 == x2:
        x2 += 1
    m = F(y2 - y1, x2 - x1)
    return [c('latex the line through two points: y', 'own', 'eq', L('y', f'The line through $({x1}, {y1})$ and $({x2}, {y2})$:'), Form(S(m) * (x_ - x1) + y1))]


@gen('L.4')
def _l4(r):
    a, b = r.randint(-5, 5), r.randint(-5, 5)
    m1, m2 = r.randint(1, 4), -r.randint(1, 4)
    return [c('latex the intersection of two lines', 'own', 'eq',
              L('(x, y)', f'The lines $y = {m1}x + {b - m1 * a}$ and $y = {m2}x + {b - m2 * a}$ meet at'.replace('+ -', '- ')), Tup(a, b))]


@gen('L.5')
def _l5(r):
    pts = [(0, 0), (r.randint(1, 9), 0), (r.randint(0, 9), r.randint(1, 9))]
    area = F(abs(sum(pts[i][0] * pts[(i + 1) % 3][1] - pts[(i + 1) % 3][0] * pts[i][1] for i in range(3))), 2)
    terms = ' + '.join(f'{pts[i][0]} \\cdot {pts[(i + 1) % 3][1]} - {pts[(i + 1) % 3][0]} \\cdot {pts[i][1]}' for i in range(3))
    return [
        c('numbers: shoelace written out', 'numbers', 'eq', L(f'\\frac{{1}}{{2}}\\left|{terms}\\right|'), Val(area)),
        c('latex [ABC] by vertices', 'own', 'eq', L('[ABC]', 'A = {}, B = {}, C = {}.'.format(*pts)), Val(area), backend=('geometry.polygon_area', (pts,))),
    ]


@gen('L.6')
def _l6(r):
    a, b, cc = r.randint(1, 9), r.randint(1, 9), r.randint(-20, 20)
    x0, y0 = r.randint(-9, 9), r.randint(-9, 9)
    v = abs(a * x0 + b * y0 + cc) / sp.sqrt(a * a + b * b)
    return [
        c('numbers: \\frac{|ax+by+c|}{\\sqrt{a^2+b^2}}', 'numbers', 'eq', L(f'\\frac{{|{a} \\cdot {par(x0)} + {b} \\cdot {par(y0)} + {par(cc)}|}}{{\\sqrt{{{a}^2+{b}^2}}}}'), Val(v)),
        c('latex the distance from a point to a line', 'own', 'eq', L('d', f'The distance from $({x0}, {y0})$ to ${a}x + {b}y + {par(cc)} = 0$ is'), Val(v)),
    ]


@gen('L.7')
def _l7(r):
    h, k, rr = r.randint(-9, 9), r.randint(-9, 9), r.randint(1, 9)
    return [c('latex the radius from a circle equation', 'own', 'eq', L('r', f'The circle $(x - {par(h)})^2 + (y - {par(k)})^2 = {rr * rr}$ has radius'), Val(rr))]


# ---------------- M. Solid geometry

@gen('M.1')
def _m1(r):
    a, b, cc = r.randint(1, 20), r.randint(1, 20), r.randint(1, 20)
    return [
        c('numbers: a \\cdot b \\cdot c', 'numbers', 'eq', L(f'{a} \\cdot {b} \\cdot {cc}'), Val(a * b * cc)),
        c('numbers: \\frac{1}{3} \\cdot B \\cdot h', 'numbers', 'eq', L(f'\\frac{{1}}{{3}} \\cdot {a * b} \\cdot {cc}'), Val(F(a * b * cc, 3))),
        c('latex V of a box', 'own', 'eq', L('V', f'A box is {a} by {b} by {cc}. Its volume is'), Val(a * b * cc)),
    ]


@gen('M.2')
def _m2(r):
    rr, h = r.randint(1, 9), r.randint(1, 9)
    return [
        c('numbers: \\frac{4}{3}\\pi \\cdot r^3', 'numbers', 'eq', L(f'\\frac{{4}}{{3}}\\pi \\cdot {rr}^3'), Val(sp.Rational(4, 3) * sp.pi * rr ** 3)),
        c('numbers: \\frac43\\pi (r)^3', 'numbers', 'eq', L(f'\\frac43\\pi ({rr})^3'), Val(sp.Rational(4, 3) * sp.pi * rr ** 3), refused_by_plan=True),
        c('numbers: \\pi \\cdot r^2 \\cdot h', 'numbers', 'eq', L(f'\\pi \\cdot {rr}^2 \\cdot {h}'), Val(sp.pi * rr * rr * h)),
        c('latex V of a sphere, radius given', 'own', 'eq', L('V', f'A sphere has radius {rr}. Its volume is'), Val(sp.Rational(4, 3) * sp.pi * rr ** 3)),
    ]


@gen('M.3')
def _m3(r):
    a, b, cc = r.randint(1, 9), r.randint(1, 9), r.randint(1, 9)
    return [c('latex the tetrahedron volume', 'own', 'eq', L('V', f'The tetrahedron with vertices (0,0,0), ({a},0,0), (0,{b},0), (0,0,{cc}) has volume'),
              Val(F(a * b * cc, 6)), backend=('geometry.tetrahedron_volume', ((0, 0, 0), (a, 0, 0), (0, b, 0), (0, 0, cc))))]


# ---------------- N. Trigonometry

_SPECIAL = [0, 15, 18, 30, 36, 45, 54, 60, 72, 75, 90, 105, 120, 135, 144, 150, 180, 210, 225, 240, 270, 300, 315, 330]


@gen('N.1')
def _n1(r):
    deg = r.choice(_SPECIAL)
    fn = r.choice(['sin', 'cos'])
    tdeg = r.choice([d for d in _SPECIAL if d % 90 != 0 or d % 180 == 0])
    q = F(deg, 180)
    rad = f'\\frac{{{q.numerator}\\pi}}{{{q.denominator}}}' if q.denominator != 1 else (f'{q.numerator}\\pi' if q.numerator != 1 else '\\pi')
    if q == 0:
        rad = '0'
    f = getattr(sp, fn)
    return [
        c('latex \\fn a^\\circ', 'own', 'eq', L(f'\\{fn} {deg}^\\circ'), Val(f(sp.pi * deg / 180))),
        c('latex \\fn(\\frac{p\\pi}{q})', 'own', 'eq', L(f'\\{fn}\\left({rad}\\right)'), Val(f(sp.pi * deg / 180))),
        c('plain fn(a°)', 'own', 'eq', P(f'{fn}({deg}°) + 1'), Val(f(sp.pi * deg / 180) + 1)),
        c('latex \\tan a^\\circ', 'own', 'eq', L(f'\\tan {tdeg}^\\circ'), Val(sp.tan(sp.pi * tdeg / 180))),
        c('latex \\fn(-a^\\circ)', 'own', 'eq', L(f'\\{fn}(-{deg}^\\circ)'), Val(f(-sp.pi * deg / 180))),
        c('latex \\fn (a + 360)^\\circ', 'own', 'eq', L(f'\\{fn} {deg + 360}^\\circ'), Val(f(sp.pi * deg / 180))),
        c('latex \\fn a^{\\circ}', 'own', 'eq', L(f'\\{fn} {deg}^{{\\circ}}'), Val(f(sp.pi * deg / 180))),
        c('near: \\tan 90^\\circ', 'near', 'eq', L('\\tan 90^\\circ'), NoValue('undefined')),
        c('near: \\fn 2 \\cdot a^\\circ (argument or product)', 'near', 'eq', L(f'\\{fn} 2 \\cdot {deg if deg else 30}^\\circ'),
          Readings(f(sp.pi * 2 * (deg if deg else 30) / 180), f(2) * (deg if deg else 30), why='fn(2a) or fn(2) times a degrees')),
        c('latex \\fn^2 a^\\circ', 'own', 'eq', L(f'\\{fn}^2 {deg}^\\circ'), Val(f(sp.pi * deg / 180) ** 2)),
        c('near: \\sin a with no degree sign (radians)', 'near', 'eq', L(f'\\sin {deg if deg else 30}'), Val(sp.sin(deg if deg else 30))),
    ]


@gen('N.2')
def _n2(r):
    deg = r.choice([10, 20, 25, 35, 40, 50, 55, 65, 70, 80, 100, 110])
    x = F(r.randint(1, 30), 10)
    return [
        c('latex \\sin a^\\circ before \\approx', 'own', 'approx', L(f'\\sin {deg}^\\circ'), Val(sp.sin(sp.pi * deg / 180))),
        c('latex \\cos x (radians) before \\approx', 'own', 'approx', L(f'\\cos {dec(x, 1)}'), Val(sp.cos(S(x)))),
        c('latex \\sin a^\\circ before =', 'own', 'eq', L(f'\\sin {deg}^\\circ'), Val(sp.sin(sp.pi * deg / 180))),
    ]


@gen('N.3')
def _n3(r):
    v, deg = r.choice([(F(1, 2), 30), (F(0), 0), (F(1), 90), (F(-1, 2), -30)])
    return [
        c('latex \\arcsin(v), degrees named', 'own', 'eq', L(f'\\arcsin\\left({frac_latex(v)}\\right)', 'In degrees,'), Val(deg)),
        c('latex \\arcsin(v), no unit', 'own', 'eq', L(f'\\arcsin\\left({frac_latex(v)}\\right)'),
          Readings(sp.asin(S(v)), deg, why='radians or degrees') if deg else Val(0)),
    ]


@gen('N.4')
def _n4(r):
    a, b = r.randint(2, 12), r.randint(2, 12)
    ang = r.choice([60, 90, 120])
    v = sp.sqrt(a * a + b * b - 2 * a * b * sp.cos(sp.pi * ang / 180))
    return [c('latex law of cosines with numbers', 'own', 'eq', L(f'\\sqrt{{{a}^2+{b}^2-2\\cdot{a}\\cdot{b}\\cos {ang}^\\circ}}'), Val(v))]


@gen('N.5')
def _n5(r):
    return [c('claim: \\sin^2 x + \\cos^2 x = 1', 'own', 'none', L('\\sin^2 x + \\cos^2 x = 1'), Truth(True)),
            c('latex \\sin^2 x + \\cos^2 x', 'own', 'eq', L('\\sin^2 x + \\cos^2 x'), Form(1))]


@gen('N.6')
def _n6(r):
    a = r.choice([10, 20, 40, 50, 70, 80])
    b = r.choice([5, 10, 20, 25, 35, 40])
    return [
        c('latex \\cos a + \\cos(a+120) + \\cos(a+240)', 'own', 'eq', L(f'\\cos {a}^\\circ + \\cos {a + 120}^\\circ + \\cos {a + 240}^\\circ'), Val(0)),
        c('latex \\sin a \\sin(60-a) \\sin(60+a)', 'own', 'eq', L(f'\\sin {b}^\\circ \\sin {60 - b}^\\circ \\sin {60 + b}^\\circ'), Val(sp.nsimplify(sp.sin(3 * sp.pi * b / 180) / 4))),
    ]


@gen('N.7')
def _n7(r):
    deg = r.choice([15, 30, 45, 60, 72, 90, 120, 135, 150, 210, 270, 300])
    q = F(r.randint(1, 11), r.choice([2, 3, 4, 6, 12]))
    return [
        c('latex deg \\cdot \\frac{\\pi}{180}', 'own', 'eq', L(f'{deg}\\cdot\\frac{{\\pi}}{{180}}'), Val(sp.pi * deg / 180)),
        c('latex rad \\cdot \\frac{180}{\\pi}', 'own', 'eq', L(f'\\frac{{{q.numerator}\\pi}}{{{q.denominator}}} \\cdot \\frac{{180}}{{\\pi}}'), Val(q * 180)),
    ]


# ---------------- O. Vectors and matrices

@gen('O.1')
def _o1(r):
    u = [r.randint(-9, 9) for _ in range(3)]
    v = [r.randint(-9, 9) for _ in range(3)]
    d = sum(a * b for a, b in zip(u, v))
    return [
        c('numbers: written out', 'numbers', 'eq', L(' + '.join(f'{par(a)} \\cdot {par(b)}' for a, b in zip(u, v))), Val(d)),
        c('latex (u) \\cdot (v)', 'own', 'eq', L(f'({",".join(map(str, u))}) \\cdot ({",".join(map(str, v))})'), Val(d), backend=('geometry.dot', (tuple(u), tuple(v)))),
        c('latex \\langle u \\rangle \\cdot \\langle v \\rangle', 'own', 'eq', L(f'\\langle {",".join(map(str, u))} \\rangle \\cdot \\langle {",".join(map(str, v))} \\rangle'), Val(d)),
    ]


@gen('O.2')
def _o2(r):
    u = [r.randint(-5, 5) for _ in range(3)]
    v = [r.randint(-5, 5) for _ in range(3)]
    cr = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    return [c('latex (u) \\times (v)', 'own', 'eq', L(f'({",".join(map(str, u))}) \\times ({",".join(map(str, v))})'), Tup(*cr), backend=('geometry.cross', (tuple(u), tuple(v))))]


@gen('O.3')
def _o3(r):
    u = [r.randint(-9, 9) for _ in range(3)]
    m = sp.sqrt(sum(a * a for a in u))
    return [
        c('latex \\|(u)\\|', 'own', 'eq', L(f'\\|({",".join(map(str, u))})\\|'), Val(m)),
        c('latex |\\langle u \\rangle|', 'own', 'eq', L(f'|\\langle {",".join(map(str, u))} \\rangle|'), Val(m)),
        c('numbers: \\sqrt{a^2 + b^2 + c^2}', 'numbers', 'eq', L('\\sqrt{' + ' + '.join(f'{par(a)}^2' for a in u) + '}'), Val(m)),
    ]


@gen('O.4')
def _o4(r):
    u = [r.randint(-9, 9) for _ in range(2)]
    v = [r.randint(-9, 9) for _ in range(2)]
    k = r.randint(2, 5)
    return [c('latex (u) + k(v)', 'own', 'eq', L(f'({u[0]},{u[1]}) + {k}({v[0]},{v[1]})'), Tup(u[0] + k * v[0], u[1] + k * v[1]))]


@gen('O.5')
def _o5(r):
    a, b, cc, d = (r.randint(-9, 9) for _ in range(4))
    m3 = [[r.randint(-5, 5) for _ in range(3)] for _ in range(3)]
    det3 = int(sp.Matrix(m3).det())
    pm3 = ' \\\\ '.join(' & '.join(map(str, row)) for row in m3)
    return [
        c('latex \\det\\begin{pmatrix}', 'own', 'eq', L(f'\\det\\begin{{pmatrix}} {a} & {b} \\\\ {cc} & {d} \\end{{pmatrix}}'), Val(a * d - b * cc),
          backend=('algebra.mat_det', ([[a, b], [cc, d]],))),
        c('latex \\begin{vmatrix}', 'own', 'eq', L(f'\\begin{{vmatrix}} {a} & {b} \\\\ {cc} & {d} \\end{{vmatrix}}'), Val(a * d - b * cc)),
        c('latex 3x3 \\det', 'own', 'eq', L(f'\\det\\begin{{pmatrix}} {pm3} \\end{{pmatrix}}'), Val(det3)),
        c('numbers: ad - bc', 'numbers', 'eq', L(f'{par(a)} \\cdot {par(d)} - {par(b)} \\cdot {par(cc)}'), Val(a * d - b * cc)),
        c('near: a matrix, no \\det', 'near', 'eq', L(f'\\begin{{pmatrix}} {a} & {b} \\\\ {cc} & {d} \\end{{pmatrix}}'), NoValue('a matrix, not a number')),
    ]


@gen('O.6')
def _o6(r):
    A = [[r.randint(-5, 5) for _ in range(2)] for _ in range(2)]
    B = [[r.randint(-5, 5) for _ in range(2)] for _ in range(2)]
    prod = sp.Matrix(A) * sp.Matrix(B)
    pm = lambda M: '\\begin{pmatrix} ' + ' \\\\ '.join(' & '.join(map(str, row)) for row in M) + ' \\end{pmatrix}'
    return [c('latex pmatrix product', 'own', 'eq', L(pm(A) + pm(B)), Tup(*[int(t) for t in prod]), backend=('algebra.mat_mul', (A, B), lambda t: tuple(v for row in t for v in row)))]


@gen('O.7')
def _o7(r):
    A = [[r.randint(-9, 9) for _ in range(3)] for _ in range(3)]
    pm = '\\begin{pmatrix} ' + ' \\\\ '.join(' & '.join(map(str, row)) for row in A) + ' \\end{pmatrix}'
    return [c('latex \\operatorname{tr}', 'own', 'eq', L(f'\\operatorname{{tr}}{pm}'), Val(A[0][0] + A[1][1] + A[2][2]), backend=('algebra.mat_trace', (A,)))]


@gen('O.8')
def _o8(r):
    xv, yv = r.randint(-9, 9), r.randint(-9, 9)
    A = [[r.randint(1, 5), r.randint(1, 5)], [r.randint(1, 5), -r.randint(1, 5)]]
    b = [A[0][0] * xv + A[0][1] * yv, A[1][0] * xv + A[1][1] * yv]
    return [c('latex A x = b \\implies x', 'own', 'eq',
              L(f'\\begin{{pmatrix}} {A[0][0]} & {A[0][1]} \\\\ {A[1][0]} & {A[1][1]} \\end{{pmatrix}} \\mathbf{{x}} = \\begin{{pmatrix}} {b[0]} \\\\ {b[1]} \\end{{pmatrix}} \\implies \\mathbf{{x}}'),
              Tup(xv, yv), backend=('algebra.mat_solve', (A, b), lambda t: tuple(t['particular'])))]


# ---------------- P. Complex numbers

I_ = sp.I


@gen('P.1')
def _p1(r):
    a, b, cc, d = (r.randint(-9, 9) for _ in range(4))
    v = sp.expand((a + b * I_) * (cc + d * I_))

    def cx(p, q):
        return f'{p}{"+" if q >= 0 else "-"}{abs(q)}i'
    n = r.randint(2, 12)
    return [
        c('latex (a+bi)(c+di)', 'own', 'eq', L(f'({cx(a, b)})({cx(cc, d)})'), Val(v)),
        c('plain (a+bi)*(c+di)', 'own', 'eq', P(f'({cx(a, b)})*({cx(cc, d)})'), Val(v)),
        c('near: i as an index', 'near', 'eq', L(f'\\sum_{{i=1}}^{{{n}}} i^2'), Val(sum(k * k for k in range(1, n + 1)))),
    ]


@gen('P.2')
def _p2(r):
    a, b = r.randint(-12, 12), r.randint(1, 12)
    return [
        c('latex |a+bi|', 'own', 'eq', L(f'|{a}+{b}i|'), Val(sp.sqrt(a * a + b * b))),
        c('numbers: \\sqrt{a^2 + b^2}', 'numbers', 'eq', L(f'\\sqrt{{{par(a)}^2+{b}^2}}'), Val(sp.sqrt(a * a + b * b))),
        c('latex \\overline{a+bi}', 'own', 'eq', L(f'\\overline{{{a}+{b}i}}'), Val(a - b * I_)),
    ]


@gen('P.3')
def _p3(r):
    n = r.randint(2, 3000)
    return [c('latex i^{n}', 'own', 'eq', L(f'i^{{{n}}}', 'Here i is the imaginary unit, $i^2 = -1$.'), Val(I_ ** n))]


@gen('P.4')
def _p4(r):
    rr, k = r.randint(1, 9), r.choice([2, 3, 4, 6])
    return [c('latex re^{i\\pi/k}', 'own', 'eq', L(f'{rr}e^{{i\\pi/{k}}}'), Val(sp.expand(rr * sp.exp(I_ * sp.pi / k), complex=True)))]


@gen('P.5')
def _p5(r):
    a, b = r.randint(-5, 5), r.randint(1, 5)
    return [c('latex x^2 + px + q = 0, complex roots', 'own', 'eq', L(f'x^2 + {par(-2 * a)}x + {a * a + b * b} = 0 \\implies x'),
              Pred(lambda v: sp.simplify(v - (a + b * I_)) == 0 or sp.simplify(v - (a - b * I_)) == 0, f'x = {a} +- {b}i'))]


# ---------------- Q. Calculus

@gen('Q.1')
def _q1(r):
    a, b, cc = r.randint(1, 9), r.randint(-9, 9), r.randint(1, 9)
    k = r.randint(1, 9)
    return [
        c('latex \\lim_{x \\to a} polynomial', 'own', 'eq', L(f'\\lim_{{x \\to {a}}} (x^2 + {par(b)})'), Val(a * a + b), backend=('symbolic.limit', (f'x^2 + {b}', 'x', a))),
        c('latex \\lim_{x \\to 0} \\frac{\\sin kx}{x}', 'own', 'eq', L(f'\\lim_{{x \\to 0}} \\frac{{\\sin {k}x}}{{x}}'), Val(k)),
        c('latex \\lim_{x \\to \\infty} rational', 'own', 'eq', L(f'\\lim_{{x \\to \\infty}} \\frac{{{cc}x^2 + 1}}{{x^2 + {a}}}'), Val(cc)),
    ]


@gen('Q.2')
def _q2(r):
    n = r.randint(2, 9)
    return [c('latex \\frac{d}{dx} x^n', 'own', 'eq', L(f'\\frac{{d}}{{dx}}(x^{{{n}}})'), Form(n * x_ ** (n - 1)), backend=('symbolic.diff', (f'x^{n}', 'x')))]


@gen('Q.3')
def _q3(r):
    n, v = r.randint(2, 5), r.randint(-5, 5)
    return [
        c("latex f'(v), f defined", 'own', 'eq', L(f"f'({v})", f'Let $f(x) = x^{{{n}}}$.'), Val(n * v ** (n - 1))),
        c("near: f'(v), f not defined", 'near', 'eq', L(f"f'({v})"), NoValue('f is not defined')),
    ]


@gen('Q.4')
def _q4(r):
    n = r.randint(1, 6)
    return [c('latex \\int x^n dx', 'own', 'eq', L(f'\\int x^{{{n}}}\\,dx'), Form(x_ ** (n + 1) / (n + 1), const=True))]


@gen('Q.5')
def _q5(r):
    n, a, b = r.randint(1, 4), r.randint(0, 3), r.randint(4, 6)
    v = F(b ** (n + 1) - a ** (n + 1), n + 1)
    return [
        c('latex \\int_a^b x^n dx', 'own', 'eq', L(f'\\int_{{{a}}}^{{{b}}} x^{{{n}}}\\,dx'), Val(v), backend=('symbolic.integrate_definite', (f'x^{n}', 'x', a, b))),
        c('numbers: F(b) - F(a)', 'numbers', 'eq', L(f'\\frac{{{b}^{{{n + 1}}}}}{{{n + 1}}} - \\frac{{{a}^{{{n + 1}}}}}{{{n + 1}}}'), Val(v)),
    ]


@gen('Q.6')
def _q6(r):
    k = r.randint(2, 5)
    return [c('latex the Taylor polynomial of e^x', 'own', 'eq', L(f'T_{{{k}}}(x)', f'The degree-{k} Taylor polynomial of $e^x$ at 0:'),
              Form(sum(x_ ** j / sp.factorial(j) for j in range(k + 1))))]


@gen('Q.7')
def _q7(r):
    a, b, cc = r.randint(1, 5), r.randint(-20, 20), r.randint(-9, 9)
    return [c('latex \\min of a quadratic', 'own', 'eq', L(f'\\min_x ({a}x^2 + {par(b)}x + {par(cc)})'), Val(cc - F(b * b, 4 * a)))]


@gen('Q.8')
def _q8(r):
    k = r.randint(1, 3)
    return [c("latex y' = ky, y(0) = 1: y(1)", 'own', 'eq', L('y(1)', f"Solve $y' = {k}y$, $y(0) = 1$."), Val(sp.E ** k))]


# ---------------- R. Logic and sets

@gen('R.1')
def _r1(r):
    A = sorted(set(r.sample(range(1, 10), 3)))
    B = sorted(set(r.sample(range(1, 10), 3)))
    return [c('latex \\{..\\} \\cup \\{..\\}', 'own', 'eq', L(f'\\{{{",".join(map(str, A))}\\}} \\cup \\{{{",".join(map(str, B))}\\}}'), NoValue('a set'))]


@gen('R.2')
def _r2(r):
    a, b = r.randint(10, 40), r.randint(10, 40)
    ab = r.randint(1, min(a, b))
    return [
        c('numbers: |A| + |B| - |A \\cap B|', 'numbers', 'eq', P(f'{a} + {b} - {ab}'), Val(a + b - ab)),
        c('latex |A \\cup B| with sizes given', 'own', 'eq', L('|A \\cup B|', f'$|A| = {a}$, $|B| = {b}$, $|A \\cap B| = {ab}$.'), Val(a + b - ab),
          backend=('counting.union_size', ({(0,): a, (1,): b, (0, 1): ab},))),
    ]


@gen('R.3')
def _r3(r):
    v = r.randint(1, 20)
    return [c('claim: v \\in \\{...\\}', 'own', 'none', L(f'{v} \\in \\{{1, 3, 5\\}}'), Truth(v in (1, 3, 5)))]


@gen('R.4')
def _r4(r):
    n = r.randint(2, 5)
    return [c('words: models of a disjunction', 'own', 'eq', P('N', f'The number of assignments of {n} variables that make $x_1 \\lor x_2$ true:'),
              Val(3 * 2 ** (n - 2)))]


@gen('R.5')
def _r5(r):
    return [c('claim: an implication', 'own', 'none', L('x > 2 \\implies x^2 > 4'), Truth(True))]


# ---------------- S. Units, rates, time

@gen('S.1')
def _s1(r):
    v, t = r.randint(10, 120), r.randint(1, 9)
    dollars, n = F(r.randint(100, 9999), 100), r.randint(2, 12)
    return [
        c('latex v \\text{ km/h} \\times t \\text{ h}', 'own', 'eq', L(f'{v} \\text{{ km/h}} \\times {t} \\text{{ h}}'), Val(v * t)),
        c('latex \\$ money', 'own', 'eq', L(f'\\${dec(dollars, 2)} \\times {n}'), Val(dollars * n)),
        c('plain units', 'own', 'eq', P(f'{v} km/h * {t} h'), Val(v * t)),
        c('numbers: bare', 'numbers', 'eq', P(f'{v} * {t}'), Val(v * t)),
    ]


@gen('S.2')
def _s2(r):
    k = r.randint(2, 99)
    return [c('latex k \\text{ km}, meters asked', 'own', 'eq', L(f'{k} \\text{{ km}}', 'In meters,'), Readings(k * 1000, k, why='the converted value is asked'))]


@gen('S.3')
def _s3(r):
    p, rate, n = r.randint(100, 5000), r.randint(1, 9), r.randint(2, 20)
    return [c('numbers: P(1+r)^n', 'numbers', 'eq', L(f'{p}(1.0{rate})^{{{n}}}'), Val(p * F(100 + rate, 100) ** n)),
            c('latex A, compound interest stated', 'own', 'eq', L('A', f'{p} dollars at {rate}% a year, compounded yearly, for {n} years. The balance is'),
              Val(p * F(100 + rate, 100) ** n))]


@gen('S.4')
def _s4(r):
    h1, m1, h2, m2 = r.randint(1, 11), r.randint(0, 59), r.randint(1, 11), r.randint(0, 59)
    return [c('plain h:mm + h:mm', 'own', 'eq', P(f'{h1}:{m1:02d} + {h2}:{m2:02d}'), NoValue('a clock time, not a number (a ratio reading would be wrong)'))]


# ---------------- T. Discrete optimisation and graphs

@gen('T.1')
def _t1(r):
    w = [r.randint(1, 9) for _ in range(3)]
    best = min(w[0] + w[1], w[2])
    return [c('words: shortest path', 'own', 'eq', P('d', f'Edges: A-B weight {w[0]}, B-C weight {w[1]}, A-C weight {w[2]}. The shortest distance from A to C is'),
              Val(best), backend=('search.shortest_path', ([(0, 1, w[0]), (1, 2, w[1]), (0, 2, w[2])], 0, 2), lambda t: t['dist'][2]))]


@gen('T.2')
def _t2(r):
    a, b = r.randint(1, 9), r.randint(1, 9)
    m = r.randint(5, 20)
    return [c('latex \\max of a linear objective', 'own', 'eq', L(f'\\max ({a}x + {b}y)', f'Subject to $x + y \\le {m}$, $x, y \\ge 0$:'), Val(max(a, b) * m))]


@gen('T.3')
def _t3(r):
    amount = r.randint(5, 40)
    coins = [1, 2, 5]
    ways = [1] + [0] * amount
    for cn in coins:
        for t in range(cn, amount + 1):
            ways[t] += ways[t - cn]
    return [c('words: ways to make change', 'own', 'eq', P('N', f'The number of ways to make {amount} from coins 1, 2, 5:'), Val(ways[amount]),
              backend=('search.coin_change_count', (coins, amount)))]


# ------------------------------------------------------------------------------------------------------------------------------------------

def cells():
    """The matrix: one dict per cell, with its notations (names, role, reader, refused by the plan) taken from a generator call."""
    out = []
    for cid, obj, oper, val, backend, status, numbers in MATRIX:
        notations = []
        if cid in GEN:
            for k in GEN[cid](random.Random(0)):
                notations.append(dict(name=k['notation'], role=k['role'], reader=k['reader'], refused_by_plan=k.get('refused_by_plan', False)))
        out.append(dict(id=cid, area=cid.split('.')[0], area_name=AREAS[cid.split('.')[0]], object=obj, operation=oper, value=val,
                        backend=backend, plan_status=status, plan_numbers=numbers, notations=notations))
    return out


def cases(seed=0, n=20):
    """n instances of every notation of every cell, seeded per cell so that adding a cell leaves the others' cases unchanged."""
    out = []
    for cid, *_ in MATRIX:
        g = GEN.get(cid)
        if g is None:
            continue
        rng = random.Random(f'{seed}:{cid}')
        for _ in range(n):
            for k in g(rng):
                k = dict(k)
                k['cell'] = cid
                k.setdefault('refused_by_plan', False)
                k.setdefault('backend', None)
                out.append(k)
    return out
