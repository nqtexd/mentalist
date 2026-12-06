import { Download } from "lucide-react";
import { useApi } from "./lib";
import { Panel, Tag } from "./ui";
import { Title } from "./studio";

interface Catalog {
  repository: string;
  release: string;
  commit: string;
  harbor: string;
  validation: Record<string, { nop: number; oracle: number }>;
  tasks: { slug: string; title: string; contract: string }[];
}
export function CodingFactory() {
  const catalog = useApi<Catalog>("factory/tasks");
  return (
    <>
      <Title
        title="Coding Task Factory"
        sub="Generate feature-development tasks from a pinned Click checkout for Track 1."
      />
      {catalog.isError && (
        <p role="alert">The task catalog could not be loaded.</p>
      )}
      {catalog.data && (
        <>
          <Panel
            title="Generate Harbor packages"
            subtitle="Each package includes the clean starting repository, task instructions, oracle patch and pytest verifier."
          >
            <div className="actions">
              <Tag>
                {catalog.data.repository} · {catalog.data.release}
              </Tag>
              <Tag>Harbor {catalog.data.harbor}</Tag>
            </div>
            <p>
              Starting commit{" "}
              <code style={{ overflowWrap: "anywhere" }}>
                {catalog.data.commit}
              </code>
            </p>
            <a className="button primary" href="/api/factory/packages/all">
              <Download size={16} />
              Generate all five tasks
            </a>
          </Panel>
          <Panel title="Feature tasks">
            {catalog.data.tasks.map((t) => (
              <details key={t.slug}>
                <summary>{t.title}</summary>
                <p>{t.contract}</p>
                <a href={"/api/factory/packages/" + t.slug}>
                  Generate this package ↓
                </a>
              </details>
            ))}
          </Panel>
          <Panel
            title="Run the verifier"
            subtitle="Unzip the generated bundle, then run these commands from its directory with Docker running."
          >
            <pre>
              {
                'pip install "harbor==0.25.0"\nharbor run -p duration-option -a nop -k 1\nharbor run -p duration-option -a oracle -k 1'
              }
            </pre>
            <p>
              The verifier runs Click’s original test suite and the new feature
              checks. A regression gives zero reward. With regressions passing,
              the reward is the fraction of new checks passed.
            </p>
            <h3>Recorded validation runs</h3>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>Task</th>
                    <th>Baseline reward</th>
                    <th>Oracle reward</th>
                  </tr>
                </thead>
                <tbody>
                  {catalog.data.tasks.map((task) => (
                    <tr key={task.slug}>
                      <td>{task.title}</td>
                      <td>
                        {catalog.data!.validation[task.slug].nop.toFixed(1)}
                      </td>
                      <td>
                        {catalog.data!.validation[task.slug].oracle.toFixed(1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <a href="/assets/harbor-validation.zip" download>
              Download recorded validation evidence ↓
            </a>
          </Panel>
        </>
      )}
    </>
  );
}
