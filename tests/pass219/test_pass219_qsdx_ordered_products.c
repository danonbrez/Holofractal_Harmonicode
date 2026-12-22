/* QSDX-R7 local fixture in End(Q^8), acting on column vectors.
 * Products compose right to left. All factors and products here are signed
 * permutations. Sums and differences have entries in [-2,2]. No external input.
 */
#include <stdio.h>
#include <stdbool.h>

enum { N = 8 };
typedef struct { int v[N][N]; } Matrix;

static Matrix product(Matrix a, Matrix b) {
    Matrix out = {0};
    for (int i = 0; i < N; ++i)
        for (int j = 0; j < N; ++j)
            for (int k = 0; k < N; ++k)
                out.v[i][j] += a.v[i][k] * b.v[k][j];
    return out;
}

static bool ordered(Matrix ab, Matrix ba, Matrix fourth) {
    bool nonzero = false;
    for (int i = 0; i < N; ++i) {
        for (int j = 0; j < N; ++j) {
            int x = ab.v[i][j], y = ba.v[i][j], p = fourth.v[i][j];
            int sum = x + y, diff = x - y;
            if (x != p || y != -p || sum != 0 || diff != 2 * p)
                return false;
            if (sum % 2 || diff % 2 || sum / 2 != 0 || diff / 2 != p)
                return false;
            nonzero |= p != 0;
        }
    }
    return nonzero;
}

/* Local candidate only. Store twice the symmetric and skew parts so
 * half-integral entries survive exactly. Inputs are bounded test fixtures. */
enum { D = 2 * N };
typedef struct { int v[D][D]; } Block;

/* Exact row elimination over Q for these bounded integer fixtures.
 * Divide rows by their content to control growth. A failed bound is
 * an arithmetic error, never a rank or a channel decision. */
static long long gcd_abs(long long x, long long y) {
    if (x < 0) x = -x;
    if (y < 0) y = -y;
    while (y) {
        long long remainder = x % y;
        x = y;
        y = remainder;
    }
    return x;
}

static int fixture_rank(const Block *k, bool relative) {
    long long rows[D][D];
    int n = relative ? D - 1 : D;
    const long long limit = 100000000;
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            long long v = k->v[i][j];
            /* Relative coordinates use B^T K B, B_i = e_i - e_last. */
            if (relative)
                v = v - k->v[i][n] - k->v[n][j] + k->v[n][n];
            if (v < -limit || v > limit) return -1;
            rows[i][j] = v;
        }
    }
    int rank = 0;
    for (int j = 0; j < n; ++j) {
        int pivot = rank;
        while (pivot < n && !rows[pivot][j]) ++pivot;
        if (pivot == n) continue;
        for (int col = j; col < n; ++col) {
            long long tmp = rows[rank][col];
            rows[rank][col] = rows[pivot][col];
            rows[pivot][col] = tmp;
        }
        for (int i = rank + 1; i < n; ++i) {
            long long factor = rows[i][j], content = 0;
            if (!factor) continue;
            for (int col = j; col < n; ++col) {
                /* Each difference is bounded by 2 * limit^2. */
                rows[i][col] = rows[rank][j] * rows[i][col] - factor * rows[rank][col];
                content = gcd_abs(content, rows[i][col]);
            }
            if (!content) continue;
            for (int col = j; col < n; ++col) {
                rows[i][col] /= content;
                if (rows[i][col] < -limit || rows[i][col] > limit) return -1;
            }
        }
        ++rank;
    }
    return rank;
}

enum ChannelDecision { INVALID, EXCEEDS_BOUND, FITS };

static enum ChannelDecision channel(int rank, int bound) {
    if (rank < 0 || rank > D || bound < 1) return INVALID;
    return rank <= bound ? FITS : EXCEEDS_BOUND;
}

static bool rank_controls(void) {
    Block identity = {0}, common = {0};
    for (int i = 0; i < D; ++i) {
        identity.v[i][i] = 1;
        for (int j = 0; j < D; ++j)
            common.v[i][j] = 1;
    }
    return fixture_rank(&identity, false) == D && fixture_rank(&identity, true) == D-1
        && fixture_rank(&common, false) == 1 && fixture_rank(&common, true) == 0
        && channel(1, 1) == FITS && channel(1, 0) == INVALID
        && channel(0, -1) == INVALID && channel(-1, D) == INVALID;
}

static Block coupling(Matrix a, Matrix b) {
    Block r = {0}, c = {0}, k = {0};
    for (int i = 0; i < N; ++i)
        for (int j = 0; j < N; ++j) {
            r.v[i][j] = a.v[i][j];
            r.v[N+i][N+j] = a.v[j][i];
            c.v[i][N+j] = b.v[i][j];
            c.v[N+i][j] = b.v[j][i];
        }
    for (int i = 0; i < D; ++i)
        for (int j = 0; j < D; ++j)
            for (int t = 0; t < D; ++t)
                k.v[i][j] += r.v[i][t] * c.v[j][t];
    return k;
}

static bool matches_pair(Block k, Matrix ab, Matrix ba) {
    int trace4 = 0;
    for (int i = 0; i < D; ++i)
        for (int j = 0; j < D; ++j) {
            int x = k.v[i][j], y = k.v[j][i];
            int twice_s = x + y, twice_n = x - y;
            trace4 += twice_s * twice_n;
            if ((i < N) == (j < N)) {
                if (x != 0) return false;
            } else if (i < N) {
                int u = ab.v[i][j-N], v = ba.v[i][j-N];
                if (x != u || y != v || twice_s != u + v || twice_n != u - v)
                    return false;
            }
        }
    return trace4 == 0;
}

/* A deliberately non-chiral pair exercises both halves, odd numerators,
 * and a lower block that changes if its transpose is omitted. */
static bool asymmetric_probe(void) {
    Matrix a = {0}, b = {0};
    a.v[0][0] = 1;
    a.v[0][1] = 1;
    b.v[1][0] = 1;
    Matrix ab = product(a, b), ba = product(b, a);
    Block k = coupling(a, b);
    if (fixture_rank(&k, false) != 2 || fixture_rank(&k, true) != 2)
        return false;
    if (!matches_pair(k, ab, ba) || k.v[0][N] != 1 || k.v[N][0] != 0)
        return false;
    for (int i = 0; i < N; ++i)
        for (int j = 0; j < N; ++j)
            k.v[N+i][j] = ba.v[i][j];
    return !matches_pair(k, ab, ba);
}

static int sign_bit(unsigned bits, int i) {
    return (bits & (1u << i)) ? -1 : 1;
}

#define CHECK(expr) do { if (!(expr)) { \
    fprintf(stderr, "line %d: %s failed (basis=%u, orientation=%u)\n", \
            __LINE__, #expr, basis, orientation); return 1; \
} } while (0)

int main(void) {
    if (!rank_controls()) {
        fputs("rank controls failed\n", stderr);
        return 1;
    }
    if (!asymmetric_probe()) {
        fputs("asymmetric block probe failed\n", stderr);
        return 1;
    }
    unsigned count = 0;
    for (unsigned basis = 0; basis < 256; ++basis) {
        for (unsigned orientation = 0; orientation < 16; ++orientation) {
            Matrix p = {0}, a = {0}, b = {0}, zero = {0};
            for (int i = 0; i < N; ++i) {
                int next = (i + 1) % N, opposite = (i + 4) % N;
                int s = sign_bit(basis, i);
                p.v[next][i] = s * sign_bit(basis, next);
                a.v[i][i] = sign_bit(orientation, i % 4) * (i < 4 ? 1 : -1);
                /* Construct B independently of the computed fourth power. */
                b.v[opposite][i] = -a.v[i][i] * s * sign_bit(basis, opposite);
            }
            Matrix square = product(p, p), fourth = product(square, square);
            Matrix ab = product(a, b), ba = product(b, a);
            CHECK(ordered(ab, ba, fourth));
            CHECK(!ordered(ba, ab, fourth));
            CHECK(!ordered(ab, ab, fourth));
            CHECK(!ordered(ab, ba, square));
            CHECK(!ordered(zero, zero, zero));

            /* N_local cannot be a transpose-skew part in this same basis. */
            int n04 = (ab.v[0][4] - ba.v[0][4]) / 2;
            int n40 = (ab.v[4][0] - ba.v[4][0]) / 2;
            CHECK(n04 == n40 && n04 != 0);
            Block k = coupling(a, b);
            CHECK(matches_pair(k, ab, ba));
            int full = fixture_rank(&k, false);
            int relative = fixture_rank(&k, true);
            CHECK(full == D && relative == D - 2);
            CHECK(channel(full, D) == FITS);
            CHECK(channel(full, D-1) == EXCEEDS_BOUND);
            CHECK(channel(relative, D-1) == FITS); /* Wrong dispatch would pass. */
            CHECK(!matches_pair(k, ba, ab));
            CHECK(!matches_pair(k, ab, ab));
            k.v[0][0] = 1;
            CHECK(!matches_pair(k, ab, ba));
            ++count;
        }
    }
    printf("HHS ordered products: %u cases, %u negative controls passed\n",
           count, count * 4);
    printf("Block lift: %u cases, %u negative controls passed\n",
           count + 1, count * 3 + 1);
    printf("Channel rank: %u cases, full=16 relative=14, bound 15 rejected\n", count);
    return 0;
}
