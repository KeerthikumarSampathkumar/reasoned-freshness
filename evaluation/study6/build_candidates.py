import csv, json, random, re, collections
rows = list(csv.DictReader(open('/home/claude/src/reasoned-freshness/evaluation/study6/matches.csv')))
P1 = "Not about a time-limited value acted on after its validity ended (feature, refactor, performance, test, documentation or unrelated bug)"
P2 = "Staleness by change, revocation, identity or version, not by elapsed time (condition 2)"
P3 = "Timeout added, or a time setting parsed, validated or defaulted; no expired value is acted on (METHOD 5.1 named rejection)"
P4 = "Clean-up, notification or accounting of expired entries; no expired value is used (METHOD 5.1 named rejection)"
Q='qualifies'
A = {
 4: (Q,'E2','OT','serve_stale verify mode served an expired DNS entry while a refresh was in flight, instead of verifying; fix waits for the in-flight refresh and re-reads the entry','commit message and diff'),
 10:(Q,'E1','NC','a secondary zone past its SOA expire time (Expired) still answered zone transfers; fix checks Expired before transferring','commit message and diff'),
 70:(Q,'E3','OT','cache stored and aged entries on wall-clock time (UTC() strips the monotonic reading), so a backward clock step served entries past their TTL; fix keeps monotonic time. Wrong clock, but conditions 1-4 hold','commit message and diff'),
 65:('rejected','','','refresh bookkeeping for serve_stale timeouts; no expired value is described as used','commit message and diff'),
 99:('rejected','','','freshness boundary (age == lifetime) inverted; before and after differ only in < versus <=, which the model cannot express (condition 4)','commit message'),
 1:('rejected','','',P3,'commit message'), 2:('rejected','','',P3,'commit message'),
 20:('rejected','','','shortened expiry took effect late for eviction and notification; reads already treat such entries as expired, so no expired value is served (named rejection: clean-up/notification)','commit message and diff'),
 134:('rejected','','','an entry linked with a write time from before a lock wait made expiration scans walk the whole deque: a performance failure, no expired value is used','commit message'),
 135:(Q,'E1','CW','a read extending an entry\'s lifetime sampled the clock, then loaded the deadline; a write that ended the entry in between was revived; fix re-reads the clock and checks the deadline has not passed before the CAS','commit message and diff'),
 137:(Q,'E1','CW','a JCache entry\'s deadline passed while a refresh\'s loader ran; the reload still published UPDATED and returned its value; fix re-checks expiry after the load','commit message and diff'),
 140:('rejected','','','duplicate loads when refreshing an expired entry (each caller replaced the last); the described failure is not an expired value being used','commit message'),
 193:('rejected','','','stack overflow from nested refreshes of an expired key; not a stale use','commit message'),
 199:('rejected','','','wrong event type (REMOVED instead of EXPIRED) published for an evicted expired entry; no expired value is used','commit message'),
 200:('rejected','','','an extra load and an event for a value never stored when refreshing a JCache-expired entry; no expired value is returned','commit message'),
 245:(Q,'E1','OT','with a vendor Expiry beside a JCache policy, reads moved the JCache access deadline, so a value was served past the shorter vendor lifetime (e.g. 2.5 min with a 1 min Expiry); fix leaves the vendor deadline to it','commit message'),
 302:('qualifies, over cap','E1','CW','JCache conditional writes used a clock stamp taken before the wait for the entry lock, so an entry that expired during the wait passed the expiry check; fix reads the clock inside the remapping function (A2 already had 3 cases)','commit message'),
 345:('qualifies, over cap','E1','OT','a read skipped storing a shorter deadline within tolerance, extending the entry past its deadline (A2 already had 3 cases)','commit message'),
 148:(Q,'E1','CW','AWS credentials valid when a request was signed expired while it was in flight, since the credentials cache refreshed only after expiry; fix refreshes 30 s (with jitter) before expiry','commit message and diff'),
 149:(Q,'E2','CW','requests signed just before credential expiry were rejected by S3 as expired and failed; fix retries on ExpiredToken/RequestExpired (refresh on rejection)','commit message and diff'),
 38:('rejected','','','persistent DNS cache stored monotonic seconds; the commit states this alone does not change when a loaded entry is used or refreshed, so no expired value is acted on','commit message'),
 213:('rejected','','','idle cache sessions not removed (memory); named rejection: clean-up','commit message'),
 370:(Q,'E2','OT','cache filters served responses past s-maxage when the request allowed max-stale, though s-maxage implies proxy-revalidate; fix requires revalidation','commit message'),
 48:('rejected','','','WeightExpirationPeriod read from the BlackoutPeriod setting (copy-paste): a wrong time setting; no expired weights are described as used (named rejection)','commit message'),
 104:('rejected','','',P3,'commit message'), 162:('rejected','','',P3,'commit message'),
 179:(Q,'E1','OT','hint expiry was measured from hint submission time instead of the mutation\'s creation time, so hints were replayed after their window; fix measures age from creation','commit message and diff'),
 380:(Q,'E1','NC','a Paxos most-recent-commit old enough to have expired (TTL) on other replicas was still acted on, stalling Paxos; fix ignores MRCs past that age and uses one timestamp for the read and the check','commit message and diff'),
 381:('duplicate of #380','','','cherry-pick of #380 (same message, CASSANDRA-12043)','commit message'),
 117:('rejected','','',P4,'commit message'), 116:('rejected','','',P4,'commit message'), 284:('rejected','','',P4,'commit message'),
 339:('rejected','','',P4,'commit message'), 334:('rejected','','',P4,'commit message'), 277:('rejected','','',P4,'commit message'),
 332:('rejected','','','materialized-view entries not removed when base rows expire: view maintenance across compaction and write paths, not small enough to convert (condition 4)','commit message'),
 383:('rejected','','','indexes not notified of expired rows during compaction: index maintenance, not small enough to convert (condition 4)','commit message'),
 343:('rejected','','','minimum TTL of 5 s added to cached answers (a wrong default); named rejection: time default','commit message'),
 395:('not decided (A2 project cap reached)','','','possible time case (JCache access extensions across expiry races); A2 already had 3 cases','commit message'),
 336:('not decided (A1 project cap reached)','','','possible time case (zone expiration); A1 already had 3 cases','commit message'),
 55:('rejected','','','Accord TTLs zero-initialised so data expires immediately: a wrong time value, no stale use','commit message'),
}
for o in (24,29,53,54,56,58,89,90,141,142,143,226,229,230,258,262,263,281,283,306,312):
    A.setdefault(o, ('rejected','','',P2,'commit message'))
for o in (51,59,115,125,128,145,166,169,171,178,227,259,364,41,50,110,63,64,126,186,189,190,242,287,288,289,291,293,294,9):
    A.setdefault(o, ('rejected','','',P3,'commit message'))
B = {
 2:(Q,'E1','NC','delegation verification never evaluated the signed expiresAt window; fix enforces it','advisory and fix commit'),
 3:('rejected','','','TTL decrement lost to a Go loop-variable copy, so answers reported their original TTL: a wrong time value; the decrement cannot be expressed in the model (condition 4)','advisory and fix commit'),
 12:(Q,'E1','CW','a verification result was cached until cacheTTL regardless of the token\'s exp when iat was absent, so a cache hit accepted the token after it expired; fix bounds the cache entry by exp (and maxAge)','advisory and fix commit'),
 13:('rejected','','','clockTolerance: Infinity disables exp/nbf checks: a time setting, not a stale use (named rejection)','advisory'),
 15:(Q,'E1','NC','JWT IdP checked exp and iat only when present, so tokens without them were accepted indefinitely; fix always requires them','advisory and fix commit'),
 17:(Q,'E1','NC','signature timestamps of self-managed keys were not checked against the key\'s validity window; fix adds the check','advisory and fix commit'),
 21:('rejected','','','web UI minted enrollment tokens with a fixed 24 h TTL, ignoring the configured TTL: a wrong time setting (named rejection)','advisory'),
 25:(Q,'E1','NC','token verifier lacked the IS_ACTIVE check (exp, nbf), so expired access tokens were accepted; fix adds it','advisory and fix commit'),
 32:('rejected','','','password-reset tokens used the activation lifetime setting: a wrong time setting (named rejection)','advisory'),
 38:('duplicate of B#15','','','same fix commits as B#15 (zitadel JWT IdP exp/iat)','advisory'),
 46:('no readable fix','','','no public fix commit or pull request linked','advisory'),
 50:('no readable fix','','','no public fix commit or pull request linked','advisory'),
 51:('no readable fix','','','no public fix commit or pull request linked','advisory'),
 65:('rejected','','','adds OIDC session timeouts within a large rework of WebSocket session handling: a missing feature, not small enough to convert (condition 4)','advisory and fix commit'),
 85:('no readable fix','','','no public fix commit or pull request linked','advisory'),
 89:(Q,'E1','NC','invitations were accepted until a periodic clean-up deleted expired ones; fix filters out expired invitations at use','advisory and fix commit'),
 95:(Q,'E1','NC','expired (and deleted) API tokens still authenticated; fix checks the token\'s expiration at authentication (the expiry part is the case)','advisory and fix commit'),
 100:(Q,'E1','OT','an API key was accepted past the linked OIDC token\'s expiry when no refresh token existed; fix requires both to be valid','advisory and fix commit'),
 103:(Q,'E1','NC','session JWE was created without an expiration time, so sessions were accepted after their intended lifetime; fix sets it','advisory and fix commit'),
 108:('no readable fix','','','no public fix commit or pull request linked','advisory'),
 114:(Q,'E1','OT','a restored session\'s expiry was recomputed from maxAge, so the expiry check accepted sessions past their original expiry; fix checks the original expiry','advisory and fix commit'),
 117:(Q,'E1','NC','capability chains of depth 2 skipped the expiry check of the delegated capability; fix adds it','advisory and fix commit'),
 124:(Q,'E1','NC','logout request validation did not check the request\'s timestamp validity; fix adds the check','advisory and fix commit'),
 1:('rejected','','',P2,'advisory'), 26:('rejected','','',P1,'advisory'), 42:('rejected','','',P2,'advisory'), 48:('rejected','','',P2,'advisory'),
}
REV = re.compile(r'revok|revoc|logout|log out|signout|sign out|password|delet|disabl|deactivat|rotat|permission|role|re-enable|demot|invalidat|reload|suspend|inactive|session fixation|removed|remov', re.I)
out = []
for r in rows:
    o = int(r['order'])
    base = {k: r[k] for k in ('part','order','project_id','repository','commit','date','subject')}
    if r['part'] == 'A':
        if o > 400: continue
        d = A.get(o, ('rejected','','',P1,'commit message'))
    else:
        if o > 124:
            d = ('not screened (part B reached 12 qualifying cases at #124)','','','','')
        else:
            d = B.get(o) or ('rejected','','', P2 if REV.search(r['subject']) else P1, 'advisory')
    base.update(decision=d[0], fix_class=d[1], check_pattern=d[2], reason=d[3], read_via=d[4], blind_sample='')
    out.append(base)
used = [(x['part'], int(x['order'])) for x in out if x['decision'] == Q]
cap = collections.Counter()
for x in out:
    if x['decision'] == Q:
        key = (x['part'], x['project_id'] if x['part']=='A' else x['repository'])
        cap[key] += 1; assert cap[key] <= 3, x
assert sum(1 for p,_ in used if p=='A') <= 12 and sum(1 for p,_ in used if p=='B') == 12
SEED = 20261228
blind = sorted(random.Random(SEED).sample(sorted(used), 5))
for x in out:
    if (x['part'], int(x['order'])) in blind: x['blind_sample'] = f'yes (seed {SEED})'
with open('/home/claude/src/reasoned-freshness/evaluation/study6/candidates.csv','w',newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print('used', len(used), used); print('blind', blind)
print(collections.Counter((x['part'], x['decision']) for x in out))
print('Q2', collections.Counter((x['fix_class'], x['check_pattern']) for x in out if x['decision']==Q))
print('per project A', collections.Counter(x['project_id'] for x in out if x['decision']==Q and x['part']=='A'))
