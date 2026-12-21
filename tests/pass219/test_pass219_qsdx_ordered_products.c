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

static int sign_bit(unsigned bits, int i) {
    return (bits & (1u << i)) ? -1 : 1;
}

#define CHECK(expr) do { if (!(expr)) { \
    fprintf(stderr, "line %d: %s failed (basis=%u, orientation=%u)\n", \
            __LINE__, #expr, basis, orientation); return 1; \
} } while (0)

int main(void) {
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
            ++count;
        }
    }
    printf("HHS ordered products: %u cases, %u negative controls passed\n",
           count, count * 4);
    return 0;
}
