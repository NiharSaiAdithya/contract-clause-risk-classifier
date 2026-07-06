import type { ClauseData } from "../types";
import { ClauseCard } from "./ClauseCard";

export function ClauseList({ clauses }: { clauses: ClauseData[] }) {
  return (
    <div className="clause-list">
      {clauses.map((clause) => (
        <ClauseCard key={clause.id} clause={clause} />
      ))}
    </div>
  );
}
