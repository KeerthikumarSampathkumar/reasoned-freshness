"""Study 3, part T: the 3 qualifying cases (SCREENING.md), each as `before` (the buggy
logic, read from the parent of the fix commit) and `after` (the project's fix), or
`after=None` where the fix is not expressible (METHOD 5.4).

Written on 21 December 2026, before either checker or the simulator was run on any case.
Frozen in CASES.sha256. Conversion choices are in CONVERSION.md.

v0.2 form: the same programs. No v0.2 conversion rule registered in DESIGN-v0.2.md
section 10 applies outside Kubernetes, and v0.2 gives v0.1 programs the same meaning
(FORMAL-v0.2.md, Theorem 2), so `before_v02` and `after_v02` are the v0.1 programs.

Markers (as in studies 1 and 2):
  faulty = (function, op, key): the statement the project's fix changed or replaces
  use    = (function, op, key): the statement that acted on the stale value
"""
from rf.ir import Program, Fn, Source, Sink, Cell

GH = "https://github.com/"
FAIL = [("fail", "x")]


def P(name, sources, sinks, cells, main):
    p = Program(name, sources, sinks, cells)
    p.fns["main"] = Fn("main", body=main)
    return p


CASES = []


def case(**kw):
    kw.setdefault("reason_matches", True)
    kw.setdefault("after_status", "written")
    kw["before_v02"] = kw["before"]
    kw["after_v02"] = kw["after"]
    CASES.append(kw)


# ---------------------------------------------------------------------------
# HIVE-20349: apache/hive ce36c439 (parent ce36c439^)
# ---------------------------------------------------------------------------
# DruidQueryBasedInputFormat.java:178-199  at planning time the segment locations are fetched
#     from the broker and copied into each HiveDruidSplit as plain host names (no time kept)
# (split execution happens later, in a task scheduled by Tez/MapReduce: no bound)
# DruidQueryRecordReader.java:110-115      address = split.getLocations()[0]; the query is sent to
#     that historical node; if the segment was handed over or the node is gone, the query fails
# fix: try every location in turn, then the broker (which routes with its current view)
src = {
    # locations fetched from the broker; segments move between nodes (versioned), and the split
    # keeps only the host names, not when they were fetched (may_lack_ts); no timeout is set on
    # the broker call (DruidStorageHandlerUtils.submitRequest)
    "broker_locations": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=None),
}
# the query to the historical: no freshness bound in the project (METHOD 5.2 default 0 ms);
# the HTTP client call has no explicit timeout here
snk = {"query_host": Sink(require_ms=0, max_ms=None)}
case(id="HIVE-20349", project="apache/hive",
     issue="https://issues.apache.org/jira/browse/HIVE-20349",
     commit=GH + "apache/hive/commit/ce36c439cd00bf516f6293750f8574f1d518cbe3",
     title="segment location looked up at planning, queried later after a handover",
     mechanism="T", before=P("HIVE-20349", src, snk, {}, [
         ("read", "loc", "broker_locations"),   # getInputSplits: locatedSD.getLocations()
         ("await", None),                       # split runs later in a task
         ("sink", "query_host", "loc"),         # DruidQueryRecordReader.initialize: query locations[0]
     ]),
     after=None,
     after_status="fix not expressible (METHOD 5.4): it queries the old location, lets the "
                  "node reject the query, and retries the next location and finally the broker; "
                  "neither v0.1 nor v0.2 has an action whose rejection is observed and handled",
     faulty=("main", "sink", ("query_host", "loc")), use=("main", "sink", ("query_host", "loc")))

# ---------------------------------------------------------------------------
# KAFKA-8341: apache/kafka 46a02f32 (parent 46a02f32^)
# ---------------------------------------------------------------------------
# KafkaAdminClient.java:2779-2808 listConsumerGroupOffsets: FindCoordinatorRequest, then
#     nodeId = response.node().id() and a new Call to that node with OffsetFetchRequest
# commit message: "the coordinator might move after the FindCoordinatorRequest but before the
#     follow-up request is sent. In that case we currently fail."
# fix: on NOT_COORDINATOR, find the coordinator again and retry (ConsumerGroupOperationContext)
src = {
    # FindCoordinator response: the node id is kept with no time (may_lack_ts); the coordinator
    # can move (versioned); request.timeout.ms default 30000 (AdminClientConfig.java:156)
    "coordinator_lookup": Source(clock="mono", may_lack_ts=True, versioned=True, max_ms=30_000),
}
# the follow-up group request: no freshness bound in the project (default 0 ms);
# request.timeout.ms 30000
snk = {"group_request": Sink(require_ms=0, max_ms=30_000)}
case(id="KAFKA-8341", project="apache/kafka",
     issue="https://issues.apache.org/jira/browse/KAFKA-8341",
     commit=GH + "apache/kafka/commit/46a02f3231cd6d340c622636159b9f59b4b3cb6e",
     title="coordinator found, then moves before the follow-up request; the call fails",
     mechanism="T", before=P("KAFKA-8341", src, snk, {}, [
         ("read", "coord", "coordinator_lookup"),   # FindCoordinator; nodeId = response.node().id()
         ("sink", "group_request", "coord"),        # Call to ConstantNodeIdProvider(nodeId)
     ]),
     after=None,
     after_status="fix not expressible (METHOD 5.4): it sends to the old coordinator, observes "
                  "NOT_COORDINATOR, and looks the coordinator up again; neither v0.1 nor v0.2 "
                  "has an action whose rejection is observed and handled",
     faulty=("main", "sink", ("group_request", "coord")), use=("main", "sink", ("group_request", "coord")))

# ---------------------------------------------------------------------------
# SPARK-27515 (duplicate of SPARK-23361): apache/spark 5fa438471 (parent 5fa438471^)
# ---------------------------------------------------------------------------
# Client.scala (submission): delegation tokens are obtained and put in the AM container launch
#     context
# ApplicationMaster.scala:83-111 (parent): a new AM attempt logs in with the keytab but transfers
#     the original user's tokens (from the launch context) and uses them, e.g. to access HDFS in
#     prepareLocalResources; after they expire, the new attempt fails
# fix (commit message): "the first thing the AM does when the user provides a principal and
#     keytab is to create new delegation tokens for use"
src = {
    # HDFS delegation tokens carry their issue date on the NameNode's clock
    "token_service": Source(clock="wall@namenode", max_ms=None),
}
# HDFS delegation tokens cannot be used beyond dfs.namenode.delegation.token.max-lifetime,
# default 7 days (604800000 ms); SPARK-23361's title: "Driver restart fails if it happens after
# 7 days from app submission"
snk = {"hdfs_access": Sink(require_ms=604_800_000, max_ms=None)}
cells = {"launch_context": Cell(frozenset({"Expired", "Future"}))}
case(id="SPARK-27515", project="apache/spark",
     issue="https://issues.apache.org/jira/browse/SPARK-27515",
     commit=GH + "apache/spark/commit/5fa438471110afbf4e2174df449ac79e292501f8",
     title="AM restart reuses delegation tokens from submission after they expired",
     mechanism="T,U", before=P("SPARK-27515", src, snk, cells, [
         ("read", "tok", "token_service"),      # Client: obtain tokens at submission
         ("store", "launch_context", "tok"),    # put in the AM container launch context
         ("await", None),                       # the application runs; an AM attempt fails later
         ("load", "t", "launch_context"),       # new AM attempt: transferCredentials(original, ...)
         ("sink", "hdfs_access", "t"),          # prepareLocalResources talks to HDFS
     ]),
     after=P("SPARK-27515", src, snk, cells, [
         ("read", "tok", "token_service"),
         ("store", "launch_context", "tok"),
         ("await", None),
         ("read", "t", "token_service"),        # fix: AM creates new delegation tokens first
         ("check", "t", 604_800_000, {"fresh": [("sink", "hdfs_access", "t")],
                                      "Expired": FAIL, "Future": FAIL}),
     ]),
     faulty=("main", "load", "t"), use=("main", "sink", ("hdfs_access", "t")),
     note="the fix applies when a principal and keytab are given; without them the AM still "
          "uses the submission tokens (outside the fix's scope)")
