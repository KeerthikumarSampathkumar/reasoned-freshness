"""The 11 qualifying Kubernetes controller bugs (METHOD.md, SCREENING.md), each as
`before` (the buggy logic, read from the parent of the fix commit) and `after` (the project's
fix, written as CONVERSION.md says), or `after=None` where the fix is not expressible in
v0.1 (METHOD 5.4).

Written before the checker or the simulator was run on any case. Frozen in CASES.sha256.

Markers (as in the first study):
  faulty = (function, op, key): the statement the project's fix changed or guards
  use    = (function, op, key): the statement that acted on the stale value
Line references are to the parent of the fix commit.
"""
from rf.ir import Program, Fn, Source, Sink

GH = "https://github.com/"
ARMS_SKIP = {"Superseded": [], "Expired": [], "Unknown": [], "Future": []}

# METHOD 5.2 / CONVERSION.md: reads through the controller-runtime client come from the
# informer cache: versioned objects with no observation time, read in memory.
CACHE = dict(clock="mono", versioned=True, may_lack_ts=True, max_ms=0)
# METHOD 5.2 default: no project gives a freshness bound, so 0 ms; writes use
# context.TODO() (no deadline), so no time limit on the call.
ACT = dict(require_ms=0, max_ms=None)


def P(name, sources, sinks, main):
    p = Program(name, sources, sinks, {})
    p.fns["main"] = Fn("main", body=main)
    return p


CASES = []


def case(**kw):
    kw.setdefault("reason_matches", True)
    kw.setdefault("after_status", "written")
    kw.setdefault("reverted", False)
    CASES.append(kw)


def deletion_case(cid, sources, sinks, owner_src, child_src, action, extra_actions=()):
    """The common shape: the owner object is read from the cache; its deletion timestamp
    decides; children selected by the owner's *name* are read and the action is taken."""
    body = [("read", "kids", child_src),
            ("derive", "targets", ["owner", "kids"], "first")]
    for a in extra_actions:
        body.append(("sink", a, "targets"))
    body.append(("sink", action, "targets"))
    before = P(cid, sources, sinks, [
        ("read", "owner", owner_src),
        ("derive", "deleting", ["owner"], "first"),      # DeletionTimestamp != nil
        ("if", "deleting", body, []),
    ])
    stand_in = P(cid, sources, sinks, [
        ("read", "owner", owner_src),
        ("check", "owner", 0, dict(ARMS_SKIP, fresh=[
            ("derive", "deleting", ["owner"], "first"),
            ("if", "deleting", list(body), []),
        ])),
    ])
    return before, stand_in


# ---------------------------------------------------------------------------
# CO-402: instaclustr/cassandra-operator #402, fix 91535eb (group 2, stand-in)
# ---------------------------------------------------------------------------
# cassandradatacenter_controller.go:113  r.client.Get(..., instance)          -> cdc (cache)
# finalizers.go:128                      instance.GetDeletionTimestamp() == nil
# finalizers.go:68-76                    List PVCs by datacenter and cluster *names*
# finalizers.go:84-85, 18                r.client.Delete(context.TODO(), &pvc)
src = {"cdc": Source(**CACHE), "pvcs": Source(**CACHE)}
snk = {"delete_pvcs": Sink(**ACT)}
b, a = deletion_case("CO-402", src, snk, "cdc", "pvcs", "delete_pvcs")
case(id="CO-402", project="instaclustr/cassandra-operator",
     issue=GH + "instaclustr/cassandra-operator/issues/402",
     commit=GH + "instaclustr/cassandra-operator/commit/91535eb",
     title="stale deletion timestamp of a deleted datacenter; PVCs of a new datacenter with the same names deleted",
     mechanism="V", fix_group=2, before=b, after=a,
     faulty=("main", "sink", ("delete_pvcs", "targets")), use=("main", "sink", ("delete_pvcs", "targets")))

# ---------------------------------------------------------------------------
# CO-407: instaclustr/cassandra-operator #407, fix 34e1e04 (group 2, stand-in)
# ---------------------------------------------------------------------------
# finalizers.go:168  finalizeDeletedPods: pods read from the cache (AllPodsInCDC); a pod tagged
#                    for deletion (old incarnation of a pod with the same name) is acted on
# finalizers.go:188  r.getPVCs(instance, nil) -> PVCs (cache), matched by claim *name*
# finalizers.go:200  r.deletePersistenceVolumeClaim(reqLogger, c) -> Delete (finalizers.go:18)
src = {"pods": Source(**CACHE), "pvcs": Source(**CACHE)}
snk = {"delete_pvc": Sink(**ACT)}
b, a = deletion_case("CO-407", src, snk, "pods", "pvcs", "delete_pvc")
case(id="CO-407", project="instaclustr/cassandra-operator",
     issue=GH + "instaclustr/cassandra-operator/issues/407",
     commit=GH + "instaclustr/cassandra-operator/commit/34e1e04",
     title="stale view of a pod tagged for deletion; the PVC of the live pod with the same name deleted",
     mechanism="V", fix_group=2, before=b, after=a,
     faulty=("main", "sink", ("delete_pvc", "targets")), use=("main", "sink", ("delete_pvc", "targets")))

# ---------------------------------------------------------------------------
# CK-316: Orange-OpenSource/casskop #316, fix 2b265f0 (REVERTED cf38285) (group 2, stand-in)
# ---------------------------------------------------------------------------
# cassandracluster_controller.go:97  rcc.Client.Get(..., cc)                 -> cc (cache)
# reconcile.go:464-465               if cc.DeletionTimestamp != nil && cc.Spec.DeletePVC { rcc.DeletePVCs(...) }
# pvc.go:43-46                       ListPVC by label selector (cluster *name*, dc-rack)
# pvc.go:61                          deletePVC
src = {"cc": Source(**CACHE), "pvcs": Source(**CACHE)}
snk = {"delete_pvcs": Sink(**ACT)}
b, a = deletion_case("CK-316", src, snk, "cc", "pvcs", "delete_pvcs")
case(id="CK-316", project="Orange-OpenSource/casskop",
     issue=GH + "Orange-OpenSource/casskop/issues/316",
     commit=GH + "Orange-OpenSource/casskop/commit/2b265f0",
     title="stale deletion timestamp of an earlier cluster; the new cluster's PVCs deleted (fix later reverted)",
     mechanism="V", fix_group=2, reverted=True, before=b, after=a,
     faulty=("main", "sink", ("delete_pvcs", "targets")), use=("main", "sink", ("delete_pvcs", "targets")))

# ---------------------------------------------------------------------------
# ECK-5249: elastic/cloud-on-k8s #5249, fix a1f1f001 (#5273) (group 1, METHOD 5.4)
# ---------------------------------------------------------------------------
# elasticsearch_controller.go:212-215  Get Elasticsearch -> IsNotFound (stale cache) -> onDelete
# elasticsearch_controller.go:349      GarbageCollectSoftOwnedSecrets(r.Client, es, esv1.Kind)
# secret.go:142                        List secrets soft-owned by the cluster *name*
# secret.go:161                        c.Delete(context.Background(), &s)
src = {"es": Source(**CACHE), "secrets": Source(**CACHE)}
snk = {"delete_secrets": Sink(**ACT)}
b, _ = deletion_case("ECK-5249", src, snk, "es", "secrets", "delete_secrets")
case(id="ECK-5249", project="elastic/cloud-on-k8s",
     issue=GH + "elastic/cloud-on-k8s/issues/5249",
     commit=GH + "elastic/cloud-on-k8s/commit/a1f1f001",
     title="stale view shows the cluster as deleted; secrets used by the re-created cluster garbage-collected",
     mechanism="V", fix_group=1, before=b, after=None,
     after_status="fix not expressible in v0.1 (METHOD 5.4: UID precondition on delete)",
     faulty=("main", "sink", ("delete_secrets", "targets")), use=("main", "sink", ("delete_secrets", "targets")))

# ---------------------------------------------------------------------------
# PSMDB-430: percona/percona-server-mongodb-operator K8SPSMDB-430, fix 1334430a (#629)
# (group 2, stand-in)
# ---------------------------------------------------------------------------
# psmdb_controller.go:193   r.client.Get(..., cr)                 -> cr (cache)
# psmdb_controller.go:225   r.checkFinalizers(cr)
# finalizers.go:12          if cr.ObjectMeta.DeletionTimestamp != nil
# finalizers.go:48          getAllstatefulsets(cr): List by labels (getters.go:120-123)
# finalizers.go:55          r.client.Delete(context.TODO(), &sts)
src = {"cr": Source(**CACHE), "statefulsets": Source(**CACHE)}
snk = {"delete_statefulsets": Sink(**ACT)}
b, a = deletion_case("PSMDB-430", src, snk, "cr", "statefulsets", "delete_statefulsets")
case(id="PSMDB-430", project="percona/percona-server-mongodb-operator",
     issue="https://jira.percona.com/browse/K8SPSMDB-430",
     commit=GH + "percona/percona-server-mongodb-operator/commit/1334430a",
     title="stale deletion timestamp of an earlier cluster; the new cluster's statefulsets deleted (paper Figure 5)",
     mechanism="V", fix_group=2, before=b, after=a,
     faulty=("main", "sink", ("delete_statefulsets", "targets")),
     use=("main", "sink", ("delete_statefulsets", "targets")))

# ---------------------------------------------------------------------------
# RMQ-648: rabbitmq/cluster-operator #648, fix a621a6a (PR #651) (group 1, METHOD 5.4)
# ---------------------------------------------------------------------------
# rabbitmqcluster_controller.go:88   getRabbitmqCluster -> r.Get (cache)
# rabbitmqcluster_controller.go:98   if !DeletionTimestamp.IsZero() -> prepareForDeletion (:100)
# reconcile_finalizer.go:74-91       label pods selected by app name=<cluster name>, Update each
# reconcile_finalizer.go:57          r.Client.Delete(ctx, sts)   (sts named after the cluster)
src = {"rmq": Source(**CACHE), "children": Source(**CACHE)}
snk = {"label_pods": Sink(**ACT), "delete_sts": Sink(**ACT)}
b, _ = deletion_case("RMQ-648", src, snk, "rmq", "children", "delete_sts", extra_actions=("label_pods",))
case(id="RMQ-648", project="rabbitmq/cluster-operator",
     issue=GH + "rabbitmq/cluster-operator/issues/648",
     commit=GH + "rabbitmq/cluster-operator/commit/a621a6a",
     title="stale deletion timestamp of an earlier cluster; the re-created cluster's StatefulSet deleted",
     mechanism="V", fix_group=1, before=b, after=None,
     after_status="fix not expressible in v0.1 (METHOD 5.4: UID precondition on delete)",
     faulty=("main", "sink", ("delete_sts", "targets")), use=("main", "sink", ("delete_sts", "targets")))

# ---------------------------------------------------------------------------
# RMQ-653: rabbitmq/cluster-operator #653, fix bf3f55a (#658) (group 3, monotonicity)
# ---------------------------------------------------------------------------
# rabbitmqcluster_controller.go:88    getRabbitmqCluster (cache)            -> desired spec (stale)
# rabbitmqcluster_controller.go:168   current sts (cache)
# reconcile_persistence.go:22, 98     needsPVCResize: currentCapacity.Cmp(desiredCapacity) != 0
# reconcile_persistence.go:50, 125    deleteSts -> r.Delete(ctx, currentSts, ...)
# fix: needsPVCExpand returns an error when desired < current (shrink requested)
src = {"rmq": Source(**CACHE), "sts": Source(**CACHE)}
snk = {"delete_sts_for_resize": Sink(**ACT)}
before = P("RMQ-653", src, snk, [
    ("read", "desired", "rmq"),
    ("read", "current", "sts"),
    # the project tests Cmp != 0 (any difference); the model language has no "not equal"
    # operator, so "lt" stands in. Only the simulator uses the operator, not the checker.
    ("derive", "differs", ["desired", "current"], "lt"),
    ("if", "differs", [("sink", "delete_sts_for_resize", "desired")], []),
])
after = P("RMQ-653", src, snk, [
    ("read", "desired", "rmq"),
    ("read", "current", "sts"),
    ("derive", "grows", ["desired", "current"], "gt"),       # cmp == -1: expansion
    ("derive", "shrinks", ["desired", "current"], "lt"),     # cmp == 1: refuse
    ("if", "grows", [("sink", "delete_sts_for_resize", "desired")],
     [("if", "shrinks", [("fail", "shrinking persistent volumes is not supported")], [])]),
])
case(id="RMQ-653", project="rabbitmq/cluster-operator",
     issue=GH + "rabbitmq/cluster-operator/issues/653",
     commit=GH + "rabbitmq/cluster-operator/commit/bf3f55a",
     title="stale spec (10Gi) after the PVC grew to 15Gi read as a resize request; StatefulSet deleted",
     mechanism="V", fix_group=3, before=before, after=after,
     after_status="written as the project wrote it (monotonicity, no v0.1 construct)",
     faulty=("main", "sink", ("delete_sts_for_resize", "desired")),
     use=("main", "sink", ("delete_sts_for_resize", "desired")))

# ---------------------------------------------------------------------------
# PXC-716: percona/percona-xtradb-cluster-operator K8SPXC-716, fix a8da61ad (group 1, 5.4)
# ---------------------------------------------------------------------------
# controller.go:203        r.client.Get(..., o)                     -> cluster (cache)
# controller.go:241        if o.ObjectMeta.DeletionTimestamp != nil
# controller.go:250, 253   r.deleteStatefulSet(o, sfs, true)
# controller.go:960-973    Get sts by *name* (cache), then r.client.Delete(context.TODO(), sfs.StatefulSet())
# Sieve workload: recreate (xtradb-operator-stale-state-1.yaml)
src = {"pxc": Source(**CACHE), "sts": Source(**CACHE)}
snk = {"delete_sts": Sink(**ACT)}
b, _ = deletion_case("PXC-716", src, snk, "pxc", "sts", "delete_sts")
case(id="PXC-716", project="percona/percona-xtradb-cluster-operator",
     issue="https://jira.percona.com/browse/K8SPXC-716",
     commit=GH + "percona/percona-xtradb-cluster-operator/commit/a8da61ad",
     title="stale deletion timestamp of an earlier cluster; the re-created cluster's StatefulSets deleted",
     mechanism="V", fix_group=1, before=b, after=None,
     after_status="fix not expressible in v0.1 (METHOD 5.4: ownership test plus UID precondition on delete)",
     faulty=("main", "sink", ("delete_sts", "targets")), use=("main", "sink", ("delete_sts", "targets")))

# ---------------------------------------------------------------------------
# PXC-725 (with PXC-763): K8SPXC-725/763, fix 838fb303 (#986) (group 1, METHOD 5.4)
# ---------------------------------------------------------------------------
# controller.go:203        Get cluster (cache): stale spec says the proxy is disabled
# controller.go:430 / 507  deleteStatefulSet(o, HAProxy|ProxySQL, deletePVC)
#                          -> deletePVC: List by labels, Delete each (controller.go:1119-1122)
# Sieve workloads: disable-enable-haproxy / disable-enable-proxysql (stale-state-2, -3)
src = {"pxc": Source(**CACHE), "proxy_objects": Source(**CACHE)}
snk = {"delete_proxy": Sink(**ACT)}
before = P("PXC-725", src, snk, [
    ("read", "cr", "pxc"),
    ("derive", "proxy_disabled", ["cr"], "first"),             # !o.Spec.HAProxy.Enabled
    ("if", "proxy_disabled", [
        ("read", "objs", "proxy_objects"),
        ("derive", "targets", ["cr", "objs"], "first"),
        ("sink", "delete_proxy", "targets")], []),
])
case(id="PXC-725", project="percona/percona-xtradb-cluster-operator",
     issue="https://jira.percona.com/browse/K8SPXC-725 (and K8SPXC-763)",
     commit=GH + "percona/percona-xtradb-cluster-operator/commit/838fb303",
     title="stale spec says the proxy is disabled after it was re-enabled; the new proxy and its PVCs deleted",
     mechanism="V", fix_group=1, before=before, after=None,
     after_status="fix not expressible in v0.1 (METHOD 5.4: UID precondition on delete)",
     faulty=("main", "sink", ("delete_proxy", "targets")), use=("main", "sink", ("delete_proxy", "targets")))

# ---------------------------------------------------------------------------
# ZK-312: pravega/zookeeper-operator #312, fix c25d193 (#313) (group 2, stand-in)
# ---------------------------------------------------------------------------
# zookeepercluster_controller.go:129       r.client.Get(..., instance)   -> cluster (cache)
# zookeepercluster_controller.go:668       if instance.DeletionTimestamp.IsZero() {...} else
# zookeepercluster_controller.go:678, 736  cleanUpAllPVCs -> getPVCList (:723, label app=<name>)
# zookeepercluster_controller.go:742, 755  deletePVC -> r.client.Delete(context.TODO(), pvcDelete)
src = {"zk": Source(**CACHE), "pvcs": Source(**CACHE)}
snk = {"delete_pvcs": Sink(**ACT)}
b, a = deletion_case("ZK-312", src, snk, "zk", "pvcs", "delete_pvcs")
case(id="ZK-312", project="pravega/zookeeper-operator",
     issue=GH + "pravega/zookeeper-operator/issues/312",
     commit=GH + "pravega/zookeeper-operator/commit/c25d193",
     title="stale deletion timestamp of an earlier cluster; the new cluster's PVCs deleted",
     mechanism="V", fix_group=2, before=b, after=a,
     faulty=("main", "sink", ("delete_pvcs", "targets")), use=("main", "sink", ("delete_pvcs", "targets")))

# ---------------------------------------------------------------------------
# ZK-314: pravega/zookeeper-operator #314, fix b087a7f (#326) (group 2, stand-in)
# ---------------------------------------------------------------------------
# zookeepercluster_controller.go:129       Get cluster (cache): stale spec replicas=1
# zookeepercluster_controller.go:212-213   foundSTSSize vs newSTSSize (from the stale spec)
# zookeepercluster_controller.go:233, 247  updateStatefulSet -> r.client.Update(context.TODO(), foundSts)
# fix: compare instance.ResourceVersion with the "owner-rv" label on the sts before updating;
#      if the label is missing, skip the comparison and update (zookeeperClusterFresherThanSts)
src = {"zk": Source(**CACHE), "sts": Source(**CACHE)}
snk = {"update_sts": Sink(**ACT)}
before = P("ZK-314", src, snk, [
    ("read", "cr", "zk"),
    ("read", "found", "sts"),
    ("derive", "desired_sts", ["cr", "found"], "first"),        # MakeStatefulSet(instance)
    ("sink", "update_sts", "desired_sts"),
])
after = P("ZK-314", src, snk, [
    ("read", "cr", "zk"),
    ("read", "found", "sts"),
    ("check", "cr", 0, {
        "fresh": [("derive", "desired_sts", ["cr", "found"], "first"), ("sink", "update_sts", "desired_sts")],
        "Superseded": [("fail", "Staleness: cr.ResourceVersion is smaller than labeledRV")],
        "Unknown": [("derive", "desired_sts", ["cr", "found"], "first"), ("sink", "update_sts", "desired_sts")],
        "Expired": [("fail", "stand-in: no time bound in the project's fix")],
        "Future": [("fail", "stand-in")]}),
])
case(id="ZK-314", project="pravega/zookeeper-operator",
     issue=GH + "pravega/zookeeper-operator/issues/314",
     commit=GH + "pravega/zookeeper-operator/commit/b087a7f",
     title="frozen API-server cache shows replicas=1 after a scale back to 2; StatefulSet scaled down",
     mechanism="V", fix_group=2, before=before, after=after,
     faulty=("main", "sink", ("update_sts", "desired_sts")), use=("main", "sink", ("update_sts", "desired_sts")))
