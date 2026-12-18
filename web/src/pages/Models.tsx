import { CheckCircle2, CircleX, Loader2, Play } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link } from "react-router";

import { ApiError } from "@/api/client";
import { useJob, useModel, useModels, useTrain } from "@/api/hooks";
import { useAuth, useCanteen } from "@/app/auth";
import { fmtDateTime, fmtNum, fmtPct } from "@/lib/format";
import { FeatureImportanceChart } from "@/ui/FeatureImportanceChart";
import { useToast } from "@/ui/overlays";
import { Badge, Button, EmptyState, ErrorState, Figure, Meter, PageHeader, Section, Skeleton, cx } from "@/ui/primitives";

export const STAGE: Record<string, { label: string; tone: "leaf" | "haldi" | "neutral" | "chilli" | "rain" }> = {
  champion: { label: "Champion", tone: "leaf" },
  challenger: { label: "Challenger", tone: "rain" },
  retired: { label: "Retired", tone: "neutral" },
  rejected: { label: "Rejected", tone: "neutral" },
  degraded: { label: "Degraded", tone: "chilli" },
};

type Entry = {
  algorithm: string;
  label: string;
  family: string;
  status: string;
  metrics: { r2?: number | null; mse?: number | null; mae?: number | null; rmse?: number | null; coverage80?: number | null; bias?: number | null };
  gates: { gate: string; passed: boolean; detail: string }[];
  error?: string | null;
  members?: string[] | null;
  weights?: number[] | null;
};

const GATE_LABEL: Record<string, string> = {
  beats_champion: "Beats the current champion",
  calibrated: "Ranges are calibrated",
  unbiased: "Not biased",
  cheaper: "Lower simulated cost",
  enough_history: "Enough history",
};

const fmtR2 = (v: number | null | undefined) => (v != null && Number.isFinite(v) ? v.toFixed(3) : "–");
const byRmse = (a: Entry, b: Entry) => (a.metrics.rmse ?? Infinity) - (b.metrics.rmse ?? Infinity);

export function Leaderboard({ entries }: { entries: Entry[]; moreHref?: string }) {
  const shown = [...entries].sort(byRmse);
  return (
    <div className="rim overflow-x-auto">
      <table className="w-full min-w-[680px] text-base">
        <thead>
          <tr className="border-b border-rim text-left text-sm text-muted">
            <th className="px-5 py-2.5 font-medium">Model</th>
            <th className="px-3 py-2.5 text-right font-medium">R²</th>
            <th className="px-3 py-2.5 text-right font-medium">RMSE</th>
            <th className="px-3 py-2.5 text-right font-medium">MAE</th>
            <th className="px-3 py-2.5 text-right font-medium">MSE</th>
            <th className="px-5 py-2.5 font-medium">Result</th>
          </tr>
        </thead>
        <tbody>
          {shown.map((e) => {
            const failed = e.gates.filter((g) => !g.passed);
            const selected = e.status === "selected";
            return (
              <tr key={e.algorithm} className="border-b border-steel-2 last:border-0 hover:bg-white">
                <td className="px-5 py-3">
                  <p className={cx("truncate", selected ? "font-[650]" : "font-medium")}>{e.label}</p>
                  <p className="text-sm text-muted">{e.family.replace("_", "-")}</p>
                </td>
                <td className="num px-3 py-3 text-right font-medium">{fmtR2(e.metrics.r2)}</td>
                <td className="num px-3 py-3 text-right font-medium">{fmtNum(e.metrics.rmse, 2)}</td>
                <td className="num px-3 py-3 text-right">{fmtNum(e.metrics.mae, 2)}</td>
                <td className="num px-3 py-3 text-right">{fmtNum(e.metrics.mse, 2)}</td>
                <td className="px-5 py-3 text-sm">
                  {selected ? (
                    <span className="inline-flex items-center gap-1 text-leaf">
                      <CheckCircle2 className="size-4" aria-hidden /> Selected
                    </span>
                  ) : e.status === "passed" ? (
                    <span className="text-ink-2">Passed, not the lowest RMSE</span>
                  ) : e.status === "skipped" || e.status === "failed" ? (
                    <span className="text-muted">{e.error ?? "Did not finish"}</span>
                  ) : (
                    <span className="inline-flex items-start gap-1 text-ink-2" title={failed.map((g) => g.detail).join("; ")}>
                      <CircleX className="mt-0.5 size-4 shrink-0 text-muted" aria-hidden />
                      Failed: {failed.map((g) => (GATE_LABEL[g.gate] ?? g.gate).toLowerCase()).slice(0, 2).join(", ")}
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function TrainButton() {
  const { canteen } = useCanteen();
  const { can } = useAuth();
  const train = useTrain();
  const toast = useToast();
  const qc = useQueryClient();
  const [jobId, setJobId] = useState<string | null>(null);
  const job = useJob(jobId);
  const status = job.data?.status;
  const progress = job.data?.progress as { label?: string; fraction?: number } | null | undefined;

  useEffect(() => {
    if (!jobId || !status) return;
    if (status === "succeeded") {
      const r = job.data?.result as { stage?: string; algorithm?: string; version?: number } | null;
      qc.invalidateQueries({ queryKey: ["models"] });
      qc.invalidateQueries({ queryKey: ["model"] });
      toast(
        "ok",
        r?.stage === "challenger"
          ? `v${r.version} (${r.algorithm}) passed the gates and starts its shadow week.`
          : r?.stage === "champion"
            ? `v${r?.version} is the new champion.`
            : `v${r?.version} did not pass the promotion gates, so the champion stays.`,
      );
      setJobId(null);
    } else if (status === "dead" || status === "failed") {
      toast("error", job.data?.last_error ?? "Training failed.");
      setJobId(null);
    }
  }, [jobId, status, job.data, qc, toast]);

  if (!can("models:train")) return null;
  if (jobId) {
    return (
      <div className="flex min-w-64 flex-col gap-1.5" role="status">
        <p className="inline-flex items-center gap-2 text-sm text-ink-2">
          <Loader2 className="size-4 animate-spin" aria-hidden /> {progress?.label ?? "Waiting for a worker"}
        </p>
        <Meter value={progress?.fraction ?? 0.02} tone="ink" label="Training progress" />
      </div>
    );
  }
  return (
    <Button
      icon={<Play className="size-4" />}
      busy={train.isPending}
      onClick={async () => {
        try {
          const ref = await train.mutateAsync(canteen!.id);
          setJobId(ref.job_id);
        } catch (e) {
          toast("error", e instanceof ApiError ? e.message : "Could not start training.");
        }
      }}
    >
      Retrain now
    </Button>
  );
}

export default function Models() {
  const { canteen } = useCanteen();
  const models = useModels(canteen?.id);
  const champ = models.data?.find((m) => m.stage === "champion" || m.stage === "degraded");
  const challenger = models.data?.find((m) => m.stage === "challenger");
  const latest = models.data?.[0];
  const detail = useModel(latest?.id);
  const champDetail = useModel(champ?.id);
  const mon = (champDetail.data?.monitoring ?? {}) as {
    live_r2?: number | null;
    live_mse?: number | null;
    live_mae?: number | null;
    live_rmse?: number | null;
    live_coverage80?: number;
    alerts?: string[];
    shortage_observed?: number;
    shortage_target?: number;
  };
  return (
    <div>
      <PageHeader
        title="Forecast models"
        sub="Every week FoodWise backtests Linear regression, Ridge regression, Elastic net, and LightGBM on this canteen's history and keeps whichever wins honestly. A new winner must also beat the champion live before it takes over."
        actions={<TrainButton />}
      />
      {models.isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : models.error ? (
        <ErrorState error={models.error} retry={() => models.refetch()} />
      ) : !champ ? (
        <EmptyState title="No model yet">Import history or log a few days of service, then train the first model.</EmptyState>
      ) : (
        <>
          <section className="rim mb-8 grid gap-6 px-5 py-5 md:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]" aria-label="Champion">
            <div>
              <div className="flex items-center gap-2">
                <Badge tone={STAGE[champ.stage].tone}>{STAGE[champ.stage].label}</Badge>
                <span className="text-sm text-muted">since {fmtDateTime(champ.promoted_at)}</span>
              </div>
              <h2 className="mt-2 text-2xl font-[680]" style={{ fontStretch: "114%" }}>
                <Link to={`/models/${champ.id}`} className="hover:underline">
                  {champ.label} v{champ.version}
                </Link>
              </h2>
              <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3">
                <Figure value={fmtR2(champ.r2)} label="Backtest R²" tone="leaf" />
                <Figure value={fmtNum(champ.rmse, 2)} label="Backtest RMSE" />
                <Figure value={fmtNum(champ.mae, 2)} label="Backtest MAE" />
                <Figure value={fmtNum(champ.mse, 2)} label="Backtest MSE" />
                <Figure value={mon.live_rmse != null ? fmtNum(mon.live_rmse, 2) : "–"} label={mon.live_r2 != null ? `Live RMSE, 4w (R² ${fmtR2(mon.live_r2)})` : "Live RMSE, 4 weeks"} />
                <Figure value={champ.coverage80 != null ? fmtPct(champ.coverage80) : "–"} label="80% range covered" />
              </div>
            </div>
            <div className="flex flex-col gap-3 md:border-l md:border-rim md:pl-6">
              {challenger ? (
                <div>
                  <p className="text-sm text-muted">Challenger in its shadow week</p>
                  <p className="font-[620]">
                    <Link to={`/models/${challenger.id}`} className="hover:underline">
                      {challenger.label} v{challenger.version}
                    </Link>
                  </p>
                  <p className="text-sm text-ink-2">
                    {fmtNum((challenger.shadow as { days_observed?: number } | null)?.days_observed ?? 0)} of {fmtNum((challenger.shadow as { days?: number } | null)?.days ?? 7)} days observed. It predicts silently; the kitchen still cooks the champion's plan.
                  </p>
                </div>
              ) : (
                <p className="text-sm text-muted">No challenger right now. The next weekly retrain may produce one.</p>
              )}
              {mon.alerts?.length ? (
                <ul className="flex flex-col gap-1.5 text-sm text-ink-2">
                  {mon.alerts.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
              ) : null}
            </div>
          </section>

          {detail.data ? (
            <Section
              title={`Latest training run, v${detail.data.version}`}
              sub={(() => {
                const folds = (detail.data.data_window.folds as unknown[] | undefined) ?? [];
                const foldText = folds.length ? `${folds.length} walk-forward folds` : "initial run";
                return `${fmtDateTime(detail.data.created_at)}, ${detail.data.data_window.days as number} days of history, ${foldText}, ${fmtNum(detail.data.training_seconds)} s. Scored by R², RMSE, MAE, and MSE on the folds (higher R² and lower RMSE/MAE/MSE are better).`;
              })()}
              actions={
                <Link to={`/models/${detail.data.id}`} className="text-sm text-ink-2 underline decoration-rim-strong underline-offset-4 hover:text-ink">
                  Full report
                </Link>
              }
            >
              <Leaderboard entries={detail.data.leaderboard as Entry[]} moreHref={`/models/${detail.data.id}`} />
            </Section>
          ) : null}

          {champDetail.data?.feature_importance?.length ? (
            <FeatureImportanceChart
              items={champDetail.data.feature_importance}
              method={champDetail.data.feature_importance_method}
              title={`Feature importance — ${champ.label} v${champ.version}`}
              className="mb-8"
            />
          ) : null}

          <Section title="All versions">
            <div className="rim overflow-x-auto">
              <table className="w-full min-w-[640px] text-base">
                <thead>
                  <tr className="border-b border-rim text-left text-sm text-muted">
                    <th className="px-5 py-2.5 font-medium">Version</th>
                    <th className="px-3 py-2.5 font-medium">Model</th>
                    <th className="px-3 py-2.5 font-medium">Stage</th>
                    <th className="px-3 py-2.5 text-right font-medium">R²</th>
                    <th className="px-3 py-2.5 text-right font-medium">RMSE</th>
                    <th className="px-3 py-2.5 text-right font-medium">MAE</th>
                    <th className="px-3 py-2.5 text-right font-medium">MSE</th>
                    <th className="px-3 py-2.5 text-right font-medium">80% range covered</th>
                    <th className="px-5 py-2.5 font-medium">Trained</th>
                  </tr>
                </thead>
                <tbody>
                  {models.data!.map((m) => (
                    <tr key={m.id} className="border-b border-steel-2 last:border-0 hover:bg-white">
                      <td className="px-5 py-3">
                        <Link to={`/models/${m.id}`} className="font-medium underline decoration-rim-strong underline-offset-4 hover:decoration-ink">
                          v{m.version}
                        </Link>
                      </td>
                      <td className="px-3 py-3">{m.label}</td>
                      <td className="px-3 py-3">
                        <Badge tone={STAGE[m.stage]?.tone ?? "neutral"}>{STAGE[m.stage]?.label ?? m.stage}</Badge>
                      </td>
                      <td className="num px-3 py-3 text-right">{fmtR2(m.r2)}</td>
                      <td className="num px-3 py-3 text-right">{fmtNum(m.rmse, 2)}</td>
                      <td className="num px-3 py-3 text-right">{fmtNum(m.mae, 2)}</td>
                      <td className="num px-3 py-3 text-right">{fmtNum(m.mse, 2)}</td>
                      <td className="num px-3 py-3 text-right">{m.coverage80 != null ? fmtPct(m.coverage80) : "–"}</td>
                      <td className="px-5 py-3 text-sm text-ink-2">
                        {fmtDateTime(m.created_at)}
                        {m.trigger ? <span className="text-muted">, {m.trigger}</span> : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Section>
        </>
      )}
    </div>
  );
}
