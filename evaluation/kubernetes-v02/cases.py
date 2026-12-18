"""The 11 study-2 Kubernetes cases in v0.2 form. DESIGN DATA, NOT EVIDENCE.

These bugs shaped the v0.2 rules (DESIGN-v0.2.md section 2), so this re-scoring
shows what v0.2 says about them; it cannot support v0.2. Study 3 is the test.

Conversion follows DESIGN-v0.2.md section 10, and these choices, fixed before
any v0.2 verdict on these cases was seen:

* Scope: each case models the same actions as the frozen study-2 case
  (evaluation/kubernetes/cases/cases.py), no more and no fewer. One object stands
  for each list of objects (one PVC for "the PVCs").
* Reads through the controller-runtime client come from the informer cache:
  ObjSource(has_ts=False) (R2).
* Stable fields: metadata.deletionTimestamp ("deleting") only, and uid
  (section 10). Every spec field is plain.
* Links: an owner reference with controller=true, or a UID label written when the
  owner creates the child, is strong; a UID label written later from a name match
  (CO-407) is weak; selection by name only is no link field at all.
* Snapshot: every case's reproduction is Sieve's stale-state test, in which the
  restarted controller reads every object through one lagging API server (Sun et
  al., OSDI 2022, the source of these bugs). So each case declares one snapshot
  group "S" for all its cache views. Every verdict that relies on it says so;
  evaluate.py also scores each case with no snapshot.
* Ordered versions: resourceVersion is equality-only (no KEP-5504 citation for the
  Kubernetes versions under test), so ordered=False.
* Requirements: delete -> Inc; update from the owner's spec -> NoRollback plus Inc
  (target selected through the owner); resize -> Mono on a monotone field.
* An action the code skips (a `return nil`, an ignored arm) is an empty arm.

Line references are to the fix commits; the diffs were read on 18 December 2026.
"""
from rf.ir import Program, Fn
from rf.ir2 import ObjSource, Act

GH = "https://github.com/"
SKIP = []
CASES = []

DELETE = Act(require=frozenset({"inc"}), effect="delete")
LABEL = Act(require=frozenset({"inc"}), effect="update")
APPLY = Act(require=frozenset({"norollback", "inc"}), effect="update", witness_from="owner")
RESIZE = Act(require=frozenset({"mono"}), effect="update", mono_field="size")


def owner(fields=(("deleting", "stable"), ("spec", "plain")), snap="S"):
    return ObjSource(fields=fields, snapshot=snap)


def child(fields, snap="S", **kw):
    return ObjSource(fields=fields, owner="owner", snapshot=snap, **kw)


def P(name, sources, acts, main):
    p = Program(name, sources, acts, {})
    p.fns["main"] = Fn("main", body=main)
    return p


def case(**kw):
    CASES.append(kw)


def without_snapshot(p):
    """The same program with no snapshot group (sensitivity run)."""
    q = Program(p.name + "/no-snapshot",
                {k: (ObjSource(**{**vars(s), "snapshot": None}) if isinstance(s, ObjSource) else s)
                 for k, s in p.sources.items()}, dict(p.sinks), dict(p.cells))
    q.fns = dict(p.fns)
    return q


DECIDE = [("get", "o", "owner"), ("field", "d", "o", "deleting")]
STRONG = (("owner_ref", "link_strong"), ("data", "plain"))


def strong_link_case(cid, project, issue, commit, title, child_desc):
    """Owner deleting; children selected by the owner's name (before) or by the owner's UID
    (after: a UID label written when the owner created them, or the controller reference);
    deleted by name, with no precondition, in both."""
    src = {"owner": owner(), "child": child(STRONG)}
    before = P(cid, src, {"delete": DELETE}, DECIDE + [
        ("if", "d", [("get", "c", "child"), ("act", "delete", None, "c", None)], [])])
    after = P(cid, src, {"delete": DELETE}, DECIDE + [
        ("if", "d", [("get", "c", "child"), ("check_link", "c", "o", {
            "Linked": [("act", "delete", None, "c", None)],
            "Unlinked": SKIP, "Unknown": SKIP})], [])])
    case(id=cid, project=project, issue=issue, commit=commit, title=title, kind="L",
         child=child_desc, before=before, after=after,
         predicted="rejected", predicted_why="strong link, but delete by name (R3 step 2)")


strong_link_case(
    "CO-402", "instaclustr/cassandra-operator", GH + "instaclustr/cassandra-operator/issues/402",
    GH + "instaclustr/cassandra-operator/commit/91535eb",
    "stale deletion timestamp; PVCs of a new datacenter with the same names deleted",
    "PVCs labelled with the datacenter UID at creation; listed by that label; Delete(ctx, &pvc)")
strong_link_case(
    "CK-316", "Orange-OpenSource/casskop", GH + "Orange-OpenSource/casskop/issues/316",
    GH + "Orange-OpenSource/casskop/commit/2b265f0",
    "stale deletion timestamp; the new cluster's PVCs deleted (fix later reverted)",
    "PVCs labelled with the cluster UID at creation; listed by that label; deletePVC")
strong_link_case(
    "ZK-312", "pravega/zookeeper-operator", GH + "pravega/zookeeper-operator/issues/312",
    GH + "pravega/zookeeper-operator/commit/c25d193",
    "stale deletion timestamp; the new cluster's PVCs deleted",
    "PVCs listed by app=<name> and uid=<owner UID> labels; Delete(ctx, pvcDelete)")
strong_link_case(
    "PSMDB-430", "percona/percona-server-mongodb-operator",
    GH + "percona/percona-server-mongodb-operator/pull/629",
    GH + "percona/percona-server-mongodb-operator/commit/1334430a",
    "stale deletion timestamp; the new cluster's statefulsets deleted",
    "statefulsets kept only if IsControlledBy(owner); Delete(ctx, &sts)")

# CO-407: the decision is the *pod's* deletionTimestamp (helpers.go:50, AllDeletedPods);
# the fix labels each PVC with its pod's UID by matching claim names in the cache
# (updatePVCsWithPodUid), refuses when the label is missing or different, and deletes by
# name (finalizers.go:18, no precondition).
src = {"owner": owner(fields=(("deleting", "stable"),)),
       "child": child((("pod_uid", "link_weak"), ("data", "plain")))}
case(id="CO-407", project="instaclustr/cassandra-operator",
     issue=GH + "instaclustr/cassandra-operator/issues/407",
     commit=GH + "instaclustr/cassandra-operator/commit/34e1e04",
     title="stale view of a deleted pod; the PVC of the live pod with the same name deleted",
     kind="L*", child="PVC labelled with the pod UID from a name match (weak); deleted by name",
     before=P("CO-407", src, {"delete": DELETE}, DECIDE + [
         ("if", "d", [("get", "c", "child"), ("act", "delete", None, "c", None)], [])]),
     after=P("CO-407", src, {"delete": DELETE}, DECIDE + [
         ("if", "d", [("get", "c", "child"), ("check_link", "c", "o", {
             "Linked": [("act", "delete", None, "c", None)],
             "Unlinked": SKIP, "Unknown": SKIP})], [])]),
     predicted="rejected", predicted_why="weak link and delete by name")

# RMQ-648: prepareForDeletion labels pods selected by app name=<cluster name> and Updates
# each (reconcile_finalizer.go:74-91, unchanged by the fix), then deletes the statefulset.
# The fix (utils.go statefulSetUID): Get sts by name, require GetControllerOf(sts).UID ==
# rmq UID, then Delete with Preconditions{UID: sts.UID}.
src = {"owner": owner(), "child": child(STRONG),
       "pods": ObjSource(fields=(("data", "plain"),), owner="owner", snapshot="S")}
acts = {"delete": DELETE, "label_pods": LABEL}
case(id="RMQ-648", project="rabbitmq/cluster-operator",
     issue=GH + "rabbitmq/cluster-operator/issues/648",
     commit=GH + "rabbitmq/cluster-operator/commit/a621a6a",
     title="stale deletion timestamp; the re-created cluster's StatefulSet deleted",
     kind="L+P", child="statefulset: controller reference checked, UID precondition; pods: by name",
     before=P("RMQ-648", src, acts, DECIDE + [
         ("if", "d", [("get", "pd", "pods"), ("act", "label_pods", None, "pd", None),
                      ("get", "c", "child"), ("act", "delete", None, "c", None)], [])]),
     after=P("RMQ-648", src, acts, DECIDE + [
         ("if", "d", [("get", "pd", "pods"), ("act", "label_pods", None, "pd", None),
                      ("get", "c", "child"), ("check_link", "c", "o", {
                          "Linked": [("act", "delete", None, "c", "uid")],
                          "Unlinked": SKIP, "Unknown": SKIP})], [])]),
     predicted="accepted", predicted_why="link plus UID precondition",
     note="the registered prediction considered only the statefulset delete; the pod-labelling "
          "step, modelled in study 2 and unchanged by the fix, selects pods by name")

# PXC-716: deleteStatefulSet (controller.go:960-981 at a8da61ad): Get sts by name, return if
# !IsControlledBy(sts, cr), Delete with Preconditions{UID}. Study 2 modelled the statefulset
# delete only; the PVC and secret deletions that follow (deletePVC, deleteSecrets) are outside
# that scope (see RESULTS.md).
src = {"owner": owner(), "child": child(STRONG)}
case(id="PXC-716", project="percona/percona-xtradb-cluster-operator",
     issue="https://jira.percona.com/browse/K8SPXC-716",
     commit=GH + "percona/percona-xtradb-cluster-operator/commit/a8da61ad",
     title="stale deletion timestamp; the re-created cluster's StatefulSets deleted",
     kind="L+P", child="statefulset: IsControlledBy, UID precondition",
     before=P("PXC-716", src, {"delete": DELETE}, DECIDE + [
         ("if", "d", [("get", "c", "child"), ("act", "delete", None, "c", None)], [])]),
     after=P("PXC-716", src, {"delete": DELETE}, DECIDE + [
         ("if", "d", [("get", "c", "child"), ("check_link", "c", "o", {
             "Linked": [("act", "delete", None, "c", "uid")],
             "Unlinked": SKIP, "Unknown": SKIP})], [])]),
     predicted="accepted", predicted_why="link plus UID precondition")

# ECK-5249: the cluster Get returns NotFound in the stale cache (elasticsearch_controller.go
# :212-215) -> onDelete -> GarbageCollectSoftOwnedSecrets: secrets soft-owned by the cluster
# *name* (no link field), deleted with Preconditions{UID: secret.UID} (secret.go, fix a1f1f001).
src = {"owner": owner(), "child": child((("data", "plain"),))}
case(id="ECK-5249", project="elastic/cloud-on-k8s",
     issue=GH + "elastic/cloud-on-k8s/issues/5249",
     commit=GH + "elastic/cloud-on-k8s/commit/a1f1f001",
     title="stale view shows the cluster as deleted; secrets of the re-created cluster deleted",
     kind="P", child="secrets soft-owned by name; UID precondition on each",
     before=P("ECK-5249", src, {"delete": DELETE}, [
         ("get", "o", "owner"), ("field", "u", "o", "uid"),
         ("if", "u", [], [("get", "c", "child"), ("act", "delete", None, "c", None)])]),
     after=P("ECK-5249", src, {"delete": DELETE}, [
         ("get", "o", "owner"), ("field", "u", "o", "uid"),
         ("if", "u", [], [("get", "c", "child"), ("act", "delete", None, "c", "uid")])]),
     predicted="accepted under A7", predicted_why="UID precondition; owner bound by the snapshot")

# PXC-725 (with PXC-763): the cluster's spec says the proxy is disabled (controller.go:203,
# stale) -> deleteStatefulSet(proxy, deletePVC) -> PVCs and secrets listed by labels and
# deleted with Preconditions{UID} (fix 838fb303).
src = {"owner": owner(), "child": child((("data", "plain"),))}
case(id="PXC-725", project="percona/percona-xtradb-cluster-operator",
     issue="https://jira.percona.com/browse/K8SPXC-725",
     commit=GH + "percona/percona-xtradb-cluster-operator/commit/838fb303",
     title="stale spec says the proxy is disabled after it was re-enabled; its PVCs deleted",
     kind="P", child="proxy PVCs and secrets by labels; UID precondition on each",
     before=P("PXC-725", src, {"delete": DELETE}, [
         ("get", "o", "owner"), ("field", "d", "o", "spec"),
         ("if", "d", [("get", "c", "child"), ("act", "delete", None, "c", None)], [])]),
     after=P("PXC-725", src, {"delete": DELETE}, [
         ("get", "o", "owner"), ("field", "d", "o", "spec"),
         ("if", "d", [("get", "c", "child"), ("act", "delete", None, "c", "uid")], [])]),
     predicted="accepted under A7", predicted_why="UID precondition; owner bound by the snapshot",
     note="the decision is a spec field, which can change back; R3 and amendment 2 do not let a "
          "snapshot make it a lasting fact")

# ZK-314: Get cluster (stale spec) and sts (cache); the fix records the owner's
# resourceVersion in the sts label "owner-rv" and refuses to Update if the owner's version is
# numerically smaller; if the label is missing or not a number, it updates
# (zookeeperClusterFresherThanSts). Update without precondition.
src = {"owner": owner(), "child": child((("replicas", "plain"), ("witness", "witness")))}
case(id="ZK-314", project="pravega/zookeeper-operator",
     issue=GH + "pravega/zookeeper-operator/issues/314",
     commit=GH + "pravega/zookeeper-operator/commit/b087a7f",
     title="frozen cache shows replicas=1 after a scale back to 2; StatefulSet scaled down",
     kind="V", child="statefulset updated from the owner's spec",
     before=P("ZK-314", src, {"apply": APPLY}, [
         ("get", "o", "owner"), ("get", "t", "child"), ("field", "s", "o", "spec"),
         ("act", "apply", "s", "t", None)]),
     after=P("ZK-314", src, {"apply": APPLY}, [
         ("get", "o", "owner"), ("get", "t", "child"), ("field", "w", "t", "witness"),
         ("check_version", "o", "w", {
             "NotOlder": [("field", "s", "o", "spec"), ("act", "apply", "s", "t", None)],
             "Older": SKIP,
             "Unknown": [("field", "s", "o", "spec"), ("act", "apply", "s", "t", None)]})]),
     predicted="rejected", predicted_why="fails open; resourceVersion not ordered; no pre ver")

# RMQ-653: desired capacity from the cluster spec (cache), current capacity from the sts
# (cache); the fix returns an error when desired < current (needsPVCExpand) and otherwise
# deletes the sts to expand. The operator only ever grows the capacity (the fix's own check),
# so "size" is declared monotone as an application invariant (DESIGN section 10).
src = {"owner": owner(fields=(("deleting", "stable"), ("size_req", "plain"))),
       "child": child((("size", "monotone"),))}
case(id="RMQ-653", project="rabbitmq/cluster-operator",
     issue=GH + "rabbitmq/cluster-operator/issues/653",
     commit=GH + "rabbitmq/cluster-operator/commit/bf3f55a",
     title="stale spec (10Gi) after the PVC grew to 15Gi read as a resize; StatefulSet deleted",
     kind="M", child="statefulset resized from the spec",
     before=P("RMQ-653", src, {"resize": RESIZE}, [
         ("get", "o", "owner"), ("field", "n", "o", "size_req"), ("get", "t", "child"),
         ("act", "resize", "n", "t", None)]),
     after=P("RMQ-653", src, {"resize": RESIZE}, [
         ("get", "o", "owner"), ("field", "n", "o", "size_req"), ("get", "t", "child"),
         ("check_ge", "n", "t", "size", {"Ok": [("act", "resize", "n", "t", None)],
                                          "Below": SKIP})]),
     predicted="rejected", predicted_why="a cached lower bound allows the write")
