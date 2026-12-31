"""Study 7 phase 1b: write candidates.csv from decisions written by hand, check the caps, draw the blind sample."""
import csv, random, collections
D = '/home/claude/src/reasoned-freshness/evaluation/study7/'
rows = list(csv.DictReader(open(D + 'matches.csv')))
P1 = "Not about a credential acted on or handed out after its validity ended (feature, refactor, performance, test, documentation, release or unrelated bug)"
P2 = "Validity ended by an event, identity or version (a changed object, an old revision, a stale workflow record), not by elapsed time or a scheduled rotation (condition 2; METHOD 5.4)"
P3 = "Timeout or deadline added to a call that could hang, or a time setting parsed, validated or defaulted; no expired credential is used (named rejection)"
P4 = "Clean-up, metrics, logging or status of expiry; no expired credential is used (named rejection)"
P5 = "Not a credential: the time-limited value is a DNS record, discovery result, ACME order, authorization or challenge, or other workflow state (condition 2)"
Q = 'qualifies'
CM, CMD = 'commit message', 'commit message and diff'
A = {
 1: ('rejected', '', '', 'redesign of the credential cache (advisory and mandatory windows, backoff, invalidation on rejected keys) across 983 files: a feature with mixed changes, not small enough to convert (condition 4)', CMD),
 2: ('rejected', '', '', 'refresh sent to the wrong region; not about expiry', CM),
 3: ('rejected', '', '', P1 + ' (adds token refresh support)', CM),
 4: ('rejected', '', '', 'feature (changelog type "feature"): lets a provider extend credentials that fail to refresh and caps IMDS expiry at 1 hour; no expired credential is described as used', CMD),
 5: ('rejected', '', '', P1, CM), 6: ('rejected', '', '', P1, CM), 7: ('rejected', '', '', P1 + ' (performance)', CM),
 8: ('rejected', '', '', 'feature (changelog "Features Added"): honours the issuer\'s suggested refresh time; tokens were used inside their lifetime before', CMD),
 9: ('rejected', '', '', 'context error race; not about expiry', CM),
 10: ('rejected', '', '', 'expiry reported in local time; the instant was already correct (time.ParseInLocation before and after), so no expired token is used (named rejection: time value)', CMD),
 11: ('rejected', '', '', P1, CM), 12: ('rejected', '', '', P1, CM), 13: ('rejected', '', '', P1, CM),
 14: ('rejected', '', '', 'deadlock when a token refresh fails; not a use of an expired token', CMD),
 15: ('rejected', '', '', 'release commit; the fix it lists is #16', CM),
 16: (Q, 'E3', 'OT', 'compute and IAM ID tokens were cached for one hour from receipt instead of until their exp claim, so the cache handed out expired or nearly expired tokens (401s, issue #20839); fix uses exp. Wrong time value, but conditions 1-4 hold', 'commit message, diff and linked issue'),
 17: ('rejected', '', '', 'panic when the certificate helper fails at runtime; not a use of an expired certificate', CM),
 18: (Q, 'E1', 'CW', 'DisableAsyncRefresh and EarlyTokenRefresh were dropped on several paths, so a token inside the early-refresh window was returned while a background refresh ran and could expire in flight (401); fix passes both options through and checks the token against the configured early expiry', CMD),
 19: ('rejected', '', '', P1, CM), 20: ('rejected', '', '', P1 + ' (documentation)', CM),
 21: ('rejected', '', '', 'the background refresh used the caller\'s context and could be cancelled by its timeout; the change concerns a context, and no expired token is described as used', CMD),
 22: ('rejected', '', '', P1, CM),
 23: ('rejected', '', '', 'comment and constant aligned; the commit states the error is harmless', CM),
 24: ('rejected', '', '', 'expires_in = 0 now rejected as invalid; before, the token was given an expiry of now. No expired token is described as used (named rejection: time value)', CMD),
 25: ('rejected', '', '', 'error classification for a cancelled request; not about expiry', CM),
 26: ('rejected', '', '', 'error callback on context deadline; not a credential', CM),
 27: ('rejected', '', '', 'idle connections not closed; not about expiry', CM),
 28: ('rejected', '', '', P3, CM),
 29: ('rejected', '', '', 'data race in Equal; not about expiry', CM),
 30: ('rejected', '', '', 'WaitUntilUpdated after Close; not about expiry', CM),
 31: ('rejected', '', '', P1, CM),
 32: (Q, 'E1', 'CW', 'resumed TLS sessions skipped peer verification, so a peer whose X.509-SVID had expired (or whose trust had been rotated or revoked) since the full handshake was accepted; fix re-verifies the stored peer chain on resumption and declines resumption otherwise. Qualifies through the expired-certificate path; the rotation and revocation paths are events (METHOD 5.4)', CMD),
 33: ('rejected', '', '', P1 + ' (performance)', CM), 34: ('rejected', '', '', P1 + ' (performance)', CM),
 35: ('rejected', '', '', 'finalizers removed; not about expiry', CM), 36: ('rejected', '', '', P1, CM),
 37: ('rejected', '', '', P1 + ' (opt-in client cache)', CM), 38: ('rejected', '', '', 'target rendering and ownership hardening; not about expiry', CM),
 39: ('rejected', '', '', P1 + ' (tests)', CM), 40: ('rejected', '', '', P1 + ' (token cache)', CM),
 41: ('rejected', '', '', 'sessions and connections not released; not about expiry', CM), 42: ('rejected', '', '', P1, CM),
 43: ('rejected', '', '', 'nil pointer panic on renewal-window errors; not a use of an expired certificate', CM),
 44: ('rejected', '', '', 'duplicate SANs; not about expiry', CM),
 45: ('rejected', '', '', P4 + ' (renewal message)', CM),
 46: ('rejected', '', '', P2 + ': cached ACME directory did not show a profile the server added later', CM),
 47: ('rejected', '', '', P5 + ' (ACME order finalize wait)', CM),
 48: ('rejected', '', '', P1, CM),
 49: ('rejected', '', '', P3 + '; ' + P5 + ' (ACME order)', CM),
 50: ('rejected', '', '', 'missing ownership check on a private-key Secret; not about expiry', CM),
 51: ('rejected', '', '', 'BORDERLINE. Ready=True was left on a Certificate after NotAfter because nothing re-checked it at expiry. The certificate itself is not acted on or handed out by this code; the defect is a status that goes stale (condition 2; named rejection: status of expiry)', CM),
 52: ('rejected', '', '', P1 + ' (test server)', CM),
 53: ('rejected', '', '', 'feature: default refresh margin changed from 10 s to 215 s to suit the metadata server\'s cache; no expired token is described as used', CMD),
 54: ('rejected', '', '', P1 + ' (validation)', CM),
 55: ('rejected', '', '', P1 + ' (images)', CM), 56: ('rejected', '', '', P1 + ' (dependencies)', CM),
 57: ('rejected', '', '', 'generator emitted a zero expiry for workload identity tokens (PR #6772); a wrong time value with no use of an expired token described (named rejection)', 'commit message, diff and pull request'),
 58: ('rejected', '', '', P1, CM), 59: ('rejected', '', '', P1, CM), 60: ('rejected', '', '', P1, CM),
 61: ('rejected', '', '', P1, CM), 62: ('rejected', '', '', P1, CM), 63: ('rejected', '', '', P1, CM), 64: ('rejected', '', '', P1, CM),
 65: ('rejected', '', '', P2 + ': ARI renewal window from a previous certificate revision (CertID)', CMD),
 66: ('rejected', '', '', P4 + ' (print column)', CM),
 67: ('rejected', '', '', P5 + ' (DNS challenge record TTL)', CM),
 68: ('rejected', '', '', P4 + ' (log formatting)', CM),
 69: ('rejected', '', '', P1 + ' (documentation)', CM),
 70: (Q, 'E3', 'OT', 'the webhook\'s serving-certificate renewal timer used the monotonic clock, which stops during system suspend, so after resume the webhook kept serving a certificate past its renewal moment and towards expiry; fix also polls the wall clock. Clock choice, but conditions 1-4 hold', CMD),
 71: ('rejected', '', '', P1, CM),
 72: ('rejected', '', '', P5 + ' (negative discovery cache)', CM), 73: ('rejected', '', '', P1 + ' (tests)', CM), 74: ('rejected', '', '', P1 + ' (tests)', CM),
 75: ('rejected', '', '', P1, CM), 76: ('rejected', '', '', P1 + ' (token cache made default)', CM), 77: ('rejected', '', '', P1, CM),
 78: ('rejected', '', '', 'GitHub App JWT created without an exp claim; a missing claim, not a use of an expired credential', CMD),
 79: ('rejected', '', '', P1, CM), 80: ('rejected', '', '', P1, CM), 81: ('rejected', '', '', P1, CM), 82: ('rejected', '', '', P1, CM),
 83: (Q, 'E1', 'CW', 'checkToken saw a cached Vault token as valid, but it could expire before the operation that used it (stated TOCTOU); fix treats tokens with less than 60 s left as expired', CMD),
 84: ('rejected', '', '', 'crash on a nil response when an expired token is looked up; the defect is an unhandled response, not a use of the token', CM),
 85: ('rejected', '', '', P4 + ' (cache eviction)', CM),
 86: (Q, 'E1', 'NC', 'an issuer returned an already expired certificate and cert-manager stored it (then re-issued in a loop); fix rejects a certificate past NotAfter before storing it', CMD),
 87: ('rejected', '', '', P1, CM), 88: ('rejected', '', '', P4 + ' (metric)', CM),
 89: ('rejected', '', '', P5 + ' (DNS zone cache TTL)', CM),
 90: ('rejected', '', '', 'renewal percentage inverted; renewal still happened before expiry, so no expired certificate is used (named rejection: time value)', CM),
 91: ('rejected', '', '', P1 + ' (design document)', CM),
 92: ('rejected', '', '', P1 + ' (configuration removed)', CM),
 93: ('rejected', '', '', P1 + ' (tests)', CM), 94: ('rejected', '', '', P1, CM), 95: ('rejected', '', '', P1, CM),
 96: (Q, 'E3', 'OT', 'RefreshTime was stamped at the end of a slow fetch while the requeue was a full interval, so the next check found the secret just inside its interval and skipped it, leaving the synced secret up to two refresh intervals old (issue #2812); fix stamps the start time and requeues for the remaining time', CMD),
 97: ('rejected', '', '', P1, CM), 98: ('rejected', '', '', P1, CM), 99: ('rejected', '', '', P1, CM),
 100: (Q, 'E1', 'NC', 'after a sync the controller did not requeue, so an ExternalSecret was not refreshed when its refresh interval passed and the synced secret aged without bound; fix requeues after the interval', CMD),
 101: ('rejected', '', '', P5 + ' (failed or expired ACME orders)', CM),
 102: ('rejected', '', '', P1, CM), 103: ('rejected', '', '', P1 + ' (tests)', CM), 104: ('rejected', '', '', P1 + ' (tests)', CM),
 105: ('rejected', '', '', P1 + ' (tests)', CM), 106: ('rejected', '', '', P1, CM), 107: ('rejected', '', '', P1, CM), 108: ('rejected', '', '', P1, CM),
 109: ('rejected', '', '', P2 + ': an old CertificateRequest from a previous issuance', CM),
 110: ('rejected', '', '', P4 + ' (output)', CM), 111: ('rejected', '', '', P4 + ' (metrics)', CM), 112: ('rejected', '', '', P4 + ' (status field)', CM),
 113: ('rejected', '', '', P3, CM), 114: ('rejected', '', '', P4 + ' (metrics)', CM),
 115: ('rejected', '', '', 'BORDERLINE. Automatic renewal of the webhook certificates added where the code carried a TODO for it; before, they were renewed only when their Secret changed. Read as a feature (condition 1), not a fix', CMD),
 116: ('rejected', '', '', P4 + ' (metrics)', CM),
 117: ('rejected', '', '', P5 + ' (expired ACME challenge)', CM),
 118: ('rejected', '', '', 'update loop on a status field; not a use of an expired certificate', CM),
 119: ('rejected', '', '', P4 + ' (status field)', CM), 120: ('rejected', '', '', P4 + ' (status field)', CM),
 121: ('rejected', '', '', P1 + ' (tests)', CM), 122: ('rejected', '', '', P4 + ' (status field)', CM), 123: ('rejected', '', '', P1 + ' (metrics)', CM),
 124: ('rejected', '', '', P5 + ' (expired ACME orders)', CM), 125: ('rejected', '', '', P5 + ' (expired ACME order)', CM),
 126: ('rejected', '', '', P5 + ' (expired ACME authorizations)', CM),
}
assert set(A) == set(range(1, len(rows) + 1)), sorted(set(range(1, len(rows) + 1)) - set(A))
per = collections.Counter(); out = []; used = []
for r in rows:
    o = int(r['order']); dec, fc, cp, why, via = A[o]
    if dec == Q:
        if per[r['project_id']] >= 3:
            dec = 'qualifies, over cap'
        elif len(used) >= 12:
            dec = 'not screened (stop reached)'
        else:
            per[r['project_id']] += 1; used.append(o)
    out.append(dict(r, decision=dec, fix_class=fc, check_pattern=cp, reason=why, read_via=via, blind_sample=''))
blind = random.Random(20261231).sample(sorted(used), 3)
for x in out:
    if int(x['order']) in blind:
        x['blind_sample'] = 'yes (seed 20261231)'
cols = ['order', 'project_id', 'repository', 'commit', 'date', 'subject', 'decision', 'fix_class', 'check_pattern', 'reason', 'read_via', 'blind_sample']
with open(D + 'candidates.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
    for x in out:
        w.writerow({k: x[k] for k in cols})
print('used', used, 'per project', dict(per), 'blind', sorted(blind))
print(collections.Counter(x['decision'] for x in out))
print('labels', collections.Counter(A[o][1] for o in used), collections.Counter(A[o][2] for o in used))
