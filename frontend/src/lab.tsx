import { useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Play, KeyRound, ShieldCheck } from "lucide-react";
import {
  api,
  useApi,
  names,
  prefs,
  pct,
  day,
  cats,
  effects,
  type Dataset,
  type Case,
  type Result,
  type Model,
  type Run,
} from "./lib";
import { Panel, Field, Button, Go, Tag, Empty, Evidence } from "./ui";
import { Title } from "./studio";
import { RunList } from "./overview";
export function Lab() {
  const ds = useApi<Dataset[]>("datasets"),
    models = useApi<Model[]>("models"),
    runs = useApi<Run[]>("evaluations", true),
    [params, setParams] = useSearchParams(),
    qc = useQueryClient();
  const [sel, setSel] = useState(""),
    [provider, setProvider] = useState(""),
    [name, setName] = useState("Vision experiment"),
    [count, setCount] = useState(5),
    [tokens, setTokens] = useState(512),
    [timeout, setTimeout] = useState(prefs().timeout),
    [retries, setRetries] = useState(prefs().retries),
    [concurrency, setConcurrency] = useState(prefs().concurrency),
    [temp, setTemp] = useState("");
  const dsid = sel || ds.data?.[0]?.id || "",
    dataset = ds.data?.find((x) => x.id === dsid),
    chosen = provider || models.data?.find((m) => m.configured)?.provider || "";
  const r =
      runs.data?.find((r) => r.id === params.get("run")) || runs.data?.[0],
    results = useApi<Result[]>(
      r ? "evaluations/" + r.id + "/results?limit=400" : "",
      true,
    );
  const run = useMutation({
    mutationFn: () =>
      api<Run>("evaluations", "POST", {
        dataset: dsid,
        provider: chosen,
        name,
        count,
        tokens,
        timeout,
        retries,
        concurrency,
        temperature: temp === "" ? null : +temp,
      }),
    onSuccess: async (v) => {
      setParams({ run: v.id });
      await qc.invalidateQueries();
    },
  });
  const cancel = useMutation({
    mutationFn: () => api("evaluations/" + r?.id + "/cancel", "POST"),
    onSuccess: () => qc.invalidateQueries(),
  });
  return (
    <>
      <Title
        title="Evaluation Lab"
        sub="Run controlled, repeatable experiments against real vision-language models."
      />
      {!models.data?.some((m) => m.configured) && (
        <Panel title="Connect a vision model">
          <p>
            <KeyRound /> Configure your API credentials securely on the backend
            to enable live evaluation.
          </p>
          <Go secondary to="/settings">
            View Setup Instructions
          </Go>
        </Panel>
      )}
      <Panel title="Experiment configuration">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run.mutate();
          }}
        >
          <div className="formGrid">
            <Field name="Experiment name">
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </Field>
            <Field name="Validated dataset">
              <select
                required
                value={dsid}
                onChange={(e) => setSel(e.target.value)}
              >
                <option value="">Choose dataset</option>
                {ds.data?.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} · {d.questions} questions
                  </option>
                ))}
              </select>
            </Field>
            <Field name="Vision model">
              <select
                required
                value={chosen}
                onChange={(e) => setProvider(e.target.value)}
              >
                <option value="">Select provider</option>
                {models.data?.map((m) => (
                  <option
                    disabled={!m.configured}
                    key={m.provider}
                    value={m.provider}
                  >
                    {m.provider} · {m.model || "Setup required"}
                  </option>
                ))}
              </select>
            </Field>
            {(
              [
                ["Questions", count, setCount, 1, dataset?.questions || 400],
                ["Response token limit", tokens, setTokens, 64, 4096],
                ["Timeout (seconds)", timeout, setTimeout, 5, 180],
                ["Retry limit", retries, setRetries, 0, 3],
                ["Concurrency", concurrency, setConcurrency, 1, 4],
              ] as const
            ).map(([l, v, set, min, max]) => (
              <Field key={l} name={l}>
                <input
                  type="number"
                  required
                  min={min}
                  max={max}
                  value={v}
                  onChange={(e) => set(+e.target.value)}
                />
              </Field>
            ))}
            <Field name="Temperature (optional)">
              <input
                type="number"
                placeholder="Provider default"
                step=".1"
                min="0"
                max="2"
                value={temp}
                onChange={(e) => setTemp(e.target.value)}
              />
            </Field>
          </div>
          {dataset && (
            <p>
              Validated · {dataset.categories.map((c) => names[c]).join(", ")}
            </p>
          )}
          <p>
            {count} planned image requests · up to {count * (1 + retries)}{" "}
            attempts with retries.
          </p>
          <Button
            disabled={
              !dsid ||
              !chosen ||
              run.isPending ||
              runs.data?.some((r) =>
                ["running", "cancelling"].includes(r.status),
              )
            }
          >
            <Play size={15} /> Run Evaluation
          </Button>
          {run.error && <p role="alert">{run.error.message}</p>}
        </form>
      </Panel>
      {r && (
        <Panel title={r.name} subtitle={r.model + " · " + day(r.created)}>
          <Tag>{r.status}</Tag>
          <progress value={r.metrics.attempted} max={r.planned.length} />
          <p>
            {r.metrics.attempted} of {r.planned.length} questions ·{" "}
            {r.metrics.valid} valid · {r.metrics.errors} provider errors ·{" "}
            {r.metrics.invalid} invalid ·{" "}
            {Math.max(
              0,
              Math.floor(
                ((r.finished ? Date.parse(r.finished) : Date.now()) -
                  Date.parse(r.created)) /
                  1000,
              ),
            )}{" "}
            s elapsed
          </p>
          {r.status === "running" && (
            <button onClick={() => cancel.mutate()}>Cancel evaluation</button>
          )}
          {cancel.error && <p role="alert">{cancel.error.message}</p>}
          <div className="resultList">
            {results.data?.map((v) => (
              <Link key={v.id} to={"/failures?run=" + r.id + "&case=" + v.id}>
                {v.local_id} · {v.outcome} ·{" "}
                {v.answer || v.error || "Invalid response"} ↗
              </Link>
            ))}
          </div>
        </Panel>
      )}
      <Panel title="Evaluation history">
        <RunList runs={runs.data || []} />
      </Panel>
    </>
  );
}
export function Explorer() {
  const [params] = useSearchParams(),
    [filters, setFilters] = useState<Record<string, string>>({
      run_id: params.get("run") || "",
      case_id: params.get("case") || "",
    }),
    [offset, setOffset] = useState(0),
    [id, setId] = useState(params.get("case") || "");
  const ds = useApi<Dataset[]>("datasets"),
    runs = useApi<Run[]>("evaluations", true),
    q = useApi<{ total: number; items: Result[] }>(
      "analytics/failures?" +
        new URLSearchParams({ ...filters, offset: String(offset) }),
      true,
    );
  const r =
      q.data?.items.find((x) => x.run + ":" + x.id === id || x.id === id) ||
      q.data?.items[0],
    c = useApi<Case>(r ? "cases/" + r.id : ""),
    pair = useApi<Case[]>(
      c.data?.pair ? "datasets/" + c.data.dataset + "/cases?limit=400" : "",
    ),
    responses = useApi<Result[]>(
      c.data?.pair && r ? "evaluations/" + r.run + "/results?limit=400" : "",
    );
  return (
    <>
      <Title
        title="Failure Explorer"
        sub="Inspect the image, expected answer, and model evidence for each decision."
      />
      <Panel title="Case filters">
        <div className="formGrid">
          {(
            [
              [
                "run_id",
                "Experiment",
                runs.data?.map((r) => [r.id, r.name]) || [],
              ],
              [
                "model",
                "Model",
                [...new Set(runs.data?.map((r) => r.model))].map((k) => [k, k]),
              ],
              [
                "dataset_id",
                "Dataset",
                ds.data?.map((d) => [d.id, d.name]) || [],
              ],
              ["category", "Task category", cats.map((k) => [k, names[k]])],
              [
                "difficulty",
                "Difficulty",
                ["easy", "medium", "hard"].map((k) => [k, k]),
              ],
              [
                "outcome",
                "Result",
                [
                  "correct",
                  "false match",
                  "false mismatch",
                  "incorrect abstention",
                  "failure to abstain",
                  "invalid response",
                  "provider error",
                ].map((k) => [k, k]),
              ],
              ["effect", "Visual condition", effects.map((k) => [k, k])],
            ] as [string, string, string[][]][]
          ).map(([k, l, choices]) => (
            <Field key={k} name={l}>
              <select
                value={filters[k] || ""}
                onChange={(e) => {
                  setFilters({ ...filters, case_id: "", [k]: e.target.value });
                  setOffset(0);
                  setId("");
                }}
              >
                <option value="">All</option>
                {choices.map(([v, t]) => (
                  <option value={v} key={v}>
                    {t}
                  </option>
                ))}
              </select>
            </Field>
          ))}
        </div>
      </Panel>
      {q.isError ? (
        <p role="alert">Could not retrieve evaluation cases.</p>
      ) : !r ? (
        <Panel title="Evaluated cases">
          <Empty
            icon={<ShieldCheck />}
            title="No matching failures found"
            text="Try adjusting your filters or running additional model evaluations."
          />
        </Panel>
      ) : (
        <div className="inspect">
          <Panel title={"Cases · " + q.data?.total}>
            <div className="resultList">
              {q.data?.items.map((v) => (
                <button
                  className={r === v ? "active" : ""}
                  key={v.run + v.id}
                  onClick={() => setId(v.run + ":" + v.id)}
                >
                  {v.local_id}
                  <small>
                    {v.model} · {v.outcome}
                  </small>
                </button>
              ))}
            </div>
            <div className="actions">
              <button disabled={!offset} onClick={() => setOffset(offset - 40)}>
                Previous
              </button>
              <button
                disabled={offset + 40 >= (q.data?.total || 0)}
                onClick={() => setOffset(offset + 40)}
              >
                Next
              </button>
            </div>
          </Panel>
          {c.data && (
            <Panel title={c.data.local_id} subtitle={c.data.question}>
              <Evidence c={c.data} />
              <div className="decisions">
                <div>
                  <small>Expected</small>
                  <b>{r.expected}</b>
                </div>
                <div>
                  <small>Model predicted</small>
                  <b>{r.answer || "Unavailable"}</b>
                </div>
                <Tag>{r.outcome}</Tag>
              </div>
              <h3>Model evidence</h3>
              <p>{r.evidence || r.error || "Invalid response"}</p>
              <h3>Ground-truth rationale</h3>
              <p>{c.data.rationale}</p>
              <p>
                {r.model} · {r.latency}s · self-reported confidence{" "}
                {pct(r.confidence)}
              </p>
              <p>
                {r.difficulty} · {r.transforms.join(", ") || "Clean image"}
              </p>
              <details>
                <summary>Raw response</summary>
                <pre>{r.raw ?? "No provider response"}</pre>
              </details>
              {c.data.pair && (
                <>
                  <h3>Counterfactual comparison</h3>
                  <p>
                    {pairFinding(
                      pair.data?.filter((v) => v.pair === c.data?.pair) || [],
                      responses.data || [],
                    )}
                  </p>
                  <p>Controlled change · {c.data.change}</p>
                  <div className="two">
                    {pair.data
                      ?.filter((v) => v.pair === c.data?.pair)
                      .map((v) => (
                        <div key={v.id}>
                          <Evidence c={v} />
                          <b>{v.local_id}</b>
                          <p>
                            Expected {v.expected} · Predicted{" "}
                            {responses.data?.find((z) => z.id === v.id)
                              ?.answer || "Unavailable"}
                          </p>
                        </div>
                      ))}
                  </div>
                </>
              )}
            </Panel>
          )}
        </div>
      )}
    </>
  );
}

function pairFinding(pair: Case[], results: Result[]) {
  const answers = pair.map((c) => results.find((r) => r.id === c.id)?.answer);
  if (pair.length !== 2 || answers.some((a) => !a))
    return "Both images need valid predictions for a paired finding.";
  const correct = pair.every((c, i) => c.expected === answers[i]);
  if (pair[0].pair_kind === "flip")
    return correct
      ? "Both predictions correctly tracked the change."
      : "The model missed at least one decision in this pair.";
  return (
    (answers[0] === answers[1]
      ? "Predictions remained consistent. "
      : "Predictions changed. ") +
    (correct
      ? "Both decisions were correct."
      : "At least one decision was incorrect.")
  );
}
