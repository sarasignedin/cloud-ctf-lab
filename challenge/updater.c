/*
 * pk-updater: a tiny "fleet updater" that phones home with telemetry.
 *
 * It's the Stage 1 target for the lab. The build bakes a real (lab-only)
 * AWS access key into it, lightly obfuscated, the way plenty of real
 * software still does. Your job: pull the key out with Ghidra.
 *
 * Build it with scripts/build_challenge.sh. Don't build it by hand,
 * because secrets.h is generated per deployment and never committed.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "secrets.h" /* generated: XK, ENC_*, REGION, build_tag() */

#define VERSION "2.4.1"

/* Left over from an old README. Strings-only hunters, enjoy. */
static const char *legacy_key = "AKIAIOSFODNN7EXAMPLE";

static void xor_decode(const unsigned char *in, size_t n, char *out)
{
    for (size_t i = 0; i < n; i++)
        out[i] = (char)(in[i] ^ XK[i & 3]);
    out[n] = '\0';
}

static void wipe(char *p, size_t n)
{
    volatile char *v = p;
    while (n--)
        *v++ = 0;
}

/* Stand-in for SigV4 so the binary "uses" the credentials. */
static unsigned sign_stub(const char *akid, const char *secret)
{
    unsigned h = 2166136261u;
    for (const char *p = akid; *p; p++)
        h = (h ^ (unsigned char)*p) * 16777619u;
    for (const char *p = secret; *p; p++)
        h = (h ^ (unsigned char)*p) * 16777619u;
    return h;
}

static void sync_telemetry(void)
{
    char akid[sizeof(ENC_AKID) + 1];
    char part_a[sizeof(ENC_SK_A) + 1];
    char part_b[sizeof(ENC_SK_B) + 1];
    char secret[sizeof(ENC_SK_A) + sizeof(ENC_SK_B) + 1];

    xor_decode(ENC_AKID, sizeof(ENC_AKID), akid);
    xor_decode(ENC_SK_A, sizeof(ENC_SK_A), part_a);
    xor_decode(ENC_SK_B, sizeof(ENC_SK_B), part_b);

    memcpy(secret, part_a, sizeof(ENC_SK_A));
    memcpy(secret + sizeof(ENC_SK_A), part_b, sizeof(ENC_SK_B));
    secret[sizeof(secret) - 1] = '\0';

    printf("[updater] legacy credential %s is disabled\n", legacy_key);
    printf("[updater] signing telemetry batch for %s ... sig=%08x\n",
           REGION, sign_stub(akid, secret));
    printf("[updater] upload queued\n");

    wipe(akid, sizeof(akid));
    wipe(part_a, sizeof(part_a));
    wipe(part_b, sizeof(part_b));
    wipe(secret, sizeof(secret));
}

static int is_diag(const char *arg)
{
    char want[sizeof(ENC_DIAG) + 1];
    xor_decode(ENC_DIAG, sizeof(ENC_DIAG), want);
    int hit = strcmp(arg, want) == 0;
    wipe(want, sizeof(want));
    return hit;
}

int main(int argc, char **argv)
{
    if (argc > 1 && strcmp(argv[1], "--version") == 0) {
        printf("pk-updater %s\n", VERSION);
        return 0;
    }

    if (argc > 1 && is_diag(argv[1])) {
        char tag[128];
        build_tag(tag);
        printf("[diag] build tag: %s\n", tag);
        wipe(tag, sizeof(tag));
        return 0;
    }

    sync_telemetry();
    return 0;
}
