import {
  useEffect,
  useRef,
  useState,
  type ReactNode,
  type ButtonHTMLAttributes,
} from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
import { ArrowRight, ScanLine, X, ZoomIn, Focus, ScanEye } from "lucide-react";
import { Link } from "react-router-dom";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { type Case } from "./lib";
const buttonVariants = cva("button", {
  variants: { variant: { default: "primary", outline: "secondary" } },
  defaultVariants: { variant: "default" },
});
export function Button({
  asChild,
  variant = "default",
  ...p
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  asChild?: boolean;
  variant?: "default" | "outline";
}) {
  const C = asChild ? Slot : "button";
  return <C {...p} className={buttonVariants({ variant })} />;
}
export function Go({
  to,
  children,
  secondary = false,
}: {
  to: string;
  children: ReactNode;
  secondary?: boolean;
}) {
  return (
    <Button asChild variant={secondary ? "outline" : "default"}>
      <Link to={to}>
        {children}
        <ArrowRight size={15} />
      </Link>
    </Button>
  );
}
export function Panel({
  title,
  subtitle,
  children,
  action,
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
  action?: ReactNode;
}) {
  return (
    <section className="panel">
      <div className="panelHead">
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}
export function Empty({
  title,
  text,
  children,
  icon,
}: {
  title: string;
  text: string;
  children?: ReactNode;
  icon?: ReactNode;
}) {
  return (
    <div className="empty">
      <span className="emptyIcon">{icon || <ScanLine />}</span>
      <h3>{title}</h3>
      <p>{text}</p>
      {children}
    </div>
  );
}
export function Field({
  name,
  children,
}: {
  name: string;
  children: ReactNode;
}) {
  return (
    <label className="field">
      <span>{name}</span>
      {children}
    </label>
  );
}
export function Tag({ children }: { children: ReactNode }) {
  return <span className="tag">{children}</span>;
}
export function Bars({
  data,
  percent = true,
}: {
  data: Record<string, number>;
  percent?: boolean;
}) {
  return (
    <div style={{ height: 220 }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={Object.entries(data).map(([name, v]) => ({
            name,
            value: percent ? Math.round(v * 100) : v,
          }))}
          layout="vertical"
          margin={{ left: 15, right: 20 }}
        >
          <CartesianGrid strokeDasharray="3 3" horizontal={false} />
          <XAxis
            type="number"
            unit={percent ? "%" : ""}
            domain={percent ? [0, 100] : [0, "auto"]}
          />
          <YAxis
            type="category"
            dataKey="name"
            width={105}
            tick={{ fontSize: 11 }}
          />
          <Tooltip />
          <Bar dataKey="value" fill="#167c70" radius={3} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
export function Modal({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog ref={ref} onCancel={close}>
      <header>
        <h2>{title}</h2>
        <button aria-label="Close details" onClick={close}>
          <X />
        </button>
      </header>
      {children}
    </dialog>
  );
}
export function Evidence({ c }: { c: Case }) {
  const [zoom, setZoom] = useState(1),
    [overlay, setOverlay] = useState(false);
  return (
    <div>
      <div className="imageWindow">
        <div style={{ width: zoom * 100 + "%", position: "relative" }}>
          <img
            className="scene"
            src={"/api/cases/" + c.id + "/image"}
            alt={"Generated order and package for " + c.local_id}
          />
          {overlay &&
            Object.entries(c.boxes).map(([k, [x, y, X, Y]]) => (
              <span
                key={k}
                className="box"
                style={{
                  left: x / 10 + "%",
                  top: y / 5.1 + "%",
                  width: (X - x) / 10 + "%",
                  height: (Y - y) / 5.1 + "%",
                }}
              />
            ))}
        </div>
      </div>
      <div className="actions">
        <button onClick={() => setZoom(Math.min(3, zoom + 0.5))}>
          <ZoomIn /> Zoom
        </button>
        <button onClick={() => setZoom(1)}>
          <Focus /> Fit
        </button>
        <button aria-pressed={overlay} onClick={() => setOverlay(!overlay)}>
          <ScanEye /> Critical fields
        </button>
      </div>
    </div>
  );
}
