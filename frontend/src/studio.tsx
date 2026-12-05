import { useState } from "react";
import { useQueryClient, useMutation } from "@tanstack/react-query";
import { Images, Download, Trash2, Layers3, Plus } from "lucide-react";
import {
  api,
  useApi,
  cats,
  effects,
  names,
  prefs,
  day,
  type Dataset,
  type Case,
} from "./lib";
import { Panel, Field, Button, Tag, Empty, Modal, Evidence } from "./ui";
export function Title({ title, sub }: { title: string; sub: string }) {
  return (
    <div className="pageTitle">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
    </div>
  );
}
export function Choices({
  options,
  value,
  set,
}: {
  options: string[];
  value: string[];
  set: (v: string[]) => void;
}) {
  return (
    <div className="choices">
      {options.map((k) => (
        <label key={k}>
          <input
            type="checkbox"
            checked={value.includes(k)}
            onChange={(e) =>
              set(
                e.target.checked ? [...value, k] : value.filter((x) => x !== k),
              )
            }
          />
          {names[k] || k}
        </label>
      ))}
    </div>
  );
}
export function Studio() {
  const d = prefs(),
    client = useQueryClient(),
    ds = useApi<Dataset[]>("datasets");
  const [name, setName] = useState("Mentalist Benchmark 001"),
    [count, setCount] = useState(d.count),
    [seed, setSeed] = useState(d.seed),
    [difficulty, setDifficulty] = useState(d.difficulty),
    [categories, setCategories] = useState(cats),
    [transforms, setTransforms] = useState(effects),
    [selected, setSelected] = useState(""),
    [detail, setDetail] = useState<Case | null>(null),
    [page, setPage] = useState(0),
    [msg, setMsg] = useState("");
  const id = selected || ds.data?.[0]?.id || "",
    dataset = ds.data?.find((x) => x.id === id),
    items = useApi<Case[]>(id ? "datasets/" + id + "/cases?limit=400" : "");
  const generate = useMutation({
    mutationFn: () =>
      api<Dataset>("datasets/generate", "POST", {
        name,
        count,
        seed,
        categories,
        difficulty,
        transforms,
      }),
    onSuccess: async (v) => {
      setSelected(v.id);
      setPage(0);
      setMsg("Generated and validated " + v.questions + " questions.");
      await client.invalidateQueries();
    },
  });
  async function remove(x: Dataset) {
    if (confirm("Delete " + x.name + " and its generated images?")) {
      try {
        await api("datasets/" + x.id, "DELETE");
        setSelected("");
        setPage(0);
        await client.invalidateQueries();
        setMsg("Dataset deleted.");
      } catch (e) {
        setMsg(String(e));
      }
    }
  }
  async function flag(c: Case) {
    try {
      await api("cases/" + c.id + "/review?flagged=" + !c.flagged, "PUT");
      setDetail({ ...c, flagged: !c.flagged });
      await client.invalidateQueries();
    } catch (e) {
      setMsg(String(e));
    }
  }
  return (
    <>
      <Title
        title="Dataset Studio"
        sub="Build reproducible visual challenges with independently generated ground truth."
      />
      <Panel
        title="Benchmark configuration"
        subtitle="Choose a seed, task families, and visual conditions."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            generate.mutate();
          }}
        >
          <div className="formGrid">
            <Field name="Dataset name">
              <input
                required
                maxLength={100}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </Field>
            <Field name="Base scenarios">
              <input
                type="number"
                required
                min={1}
                max={200}
                value={count}
                onChange={(e) => setCount(+e.target.value)}
              />
            </Field>
            <Field name="Random seed">
              <input
                type="number"
                required
                min={0}
                max={2147483647}
                value={seed}
                onChange={(e) => setSeed(+e.target.value)}
              />
            </Field>
            <Field name="Difficulty">
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
              >
                {["easy", "medium", "hard", "mixed"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </Field>
          </div>
          <fieldset>
            <legend>Task categories</legend>
            <Choices options={cats} value={categories} set={setCategories} />
          </fieldset>
          <fieldset title="Difficulty determines how many enabled transformations apply to each image.">
            <legend>Visual transformations</legend>
            <Choices options={effects} value={transforms} set={setTransforms} />
          </fieldset>
          <Button disabled={!categories.length || generate.isPending}>
            <Plus />
            {generate.isPending
              ? "Rendering and validating images…"
              : "Generate Benchmark"}
          </Button>
        </form>
        {generate.error && <p role="alert">{generate.error.message}</p>}
        <p role="status">{msg}</p>
      </Panel>
      <Panel title="Saved datasets">
        {ds.isError ? (
          <p role="alert">Unable to load datasets.</p>
        ) : ds.data?.length ? (
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Dataset",
                    "Base / questions",
                    "Seed",
                    "Generated",
                    "Validation",
                    "Actions",
                  ].map((s) => (
                    <th key={s}>{s}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {ds.data.map((x) => (
                  <tr key={x.id}>
                    <td>
                      <button
                        onClick={() => {
                          setSelected(x.id);
                          setPage(0);
                        }}
                      >
                        {x.name}
                      </button>
                    </td>
                    <td>
                      {x.count} / {x.questions}
                    </td>
                    <td>{x.seed}</td>
                    <td>{day(x.created)}</td>
                    <td>
                      <Tag>Validated</Tag>
                    </td>
                    <td>
                      <div className="actions">
                        <a
                          aria-label={"Export " + x.name}
                          href={"/api/datasets/" + x.id + "/export"}
                        >
                          <Download size={17} />
                        </a>
                        <button
                          aria-label={"Delete " + x.name}
                          onClick={() => remove(x)}
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty
            icon={<Images />}
            title="No benchmark datasets yet"
            text="Generate controlled visual tasks with known answers to begin your evaluation."
          />
        )}
      </Panel>
      {dataset && (
        <Panel
          title={dataset.name}
          subtitle="Select an image to inspect its evidence and answer key."
        >
          <div className="gallery">
            {items.data?.slice(page * 12, (page + 1) * 12).map((c) => (
              <button
                className="sample"
                key={c.id}
                onClick={() => setDetail(c)}
              >
                <img
                  loading="lazy"
                  src={"/api/cases/" + c.id + "/image"}
                  alt={"Inspect " + c.local_id}
                />
                <div>
                  <b>{c.local_id}</b>
                  <Tag>{c.expected}</Tag>
                  <small>
                    {names[c.category]} · {c.difficulty} ·{" "}
                    {c.flagged ? "Flagged" : "Validated"}
                  </small>
                </div>
              </button>
            ))}
          </div>
          {(items.data?.length || 0) > 12 && (
            <div className="actions">
              <button disabled={!page} onClick={() => setPage(page - 1)}>
                Previous
              </button>
              Page {page + 1}
              <button
                disabled={(page + 1) * 12 >= (items.data?.length || 0)}
                onClick={() => setPage(page + 1)}
              >
                Next
              </button>
            </div>
          )}
        </Panel>
      )}
      {detail && (
        <Modal title={detail.local_id} close={() => setDetail(null)}>
          <Evidence c={detail} />
          <h3>{detail.question}</h3>
          <Tag>{detail.expected}</Tag>
          <p>{detail.rationale}</p>
          <p>
            {names[detail.category]} · {detail.difficulty} · seed {detail.seed}{" "}
            · {detail.transforms.join(", ") || "Clean image"}
          </p>
          {detail.pair && (
            <>
              <h3>Controlled pair {detail.pair}</h3>
              <p>Changed field · {detail.change}</p>
              <div className="two">
                {items.data
                  ?.filter((c) => c.pair === detail.pair)
                  .map((c) => (
                    <div key={c.id}>
                      <Evidence c={c} />
                      <b>
                        {c.local_id} · {c.expected}
                      </b>
                    </div>
                  ))}
              </div>
            </>
          )}
          <details>
            <summary>View Ground Truth JSON</summary>
            <pre>{JSON.stringify(detail, null, 2)}</pre>
          </details>
          <button onClick={() => flag(detail)}>
            <Layers3 />
            {detail.flagged
              ? "Restore eligibility"
              : "Flag for review and exclude"}
          </button>
        </Modal>
      )}
    </>
  );
}
