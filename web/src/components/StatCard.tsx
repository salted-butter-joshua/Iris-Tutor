import { LucideIcon } from "lucide-react";
import { Card } from "./Card";

export function StatCard({
  label,
  value,
  suffix,
  icon: Icon,
  accent,
}: {
  label: string;
  value: string | number;
  suffix?: string;
  icon: LucideIcon;
  accent?: string;
}) {
  return (
    <Card className="flex flex-col gap-3 p-5">
      <div className="flex items-center justify-between">
        <span className="text-sm text-stone-500">{label}</span>
        <Icon className={`h-5 w-5 ${accent || "text-iris-600"}`} />
      </div>
      <p className="text-3xl font-semibold tracking-tight">
        {value}
        {suffix && <span className="text-lg font-normal text-stone-500">{suffix}</span>}
      </p>
    </Card>
  );
}
