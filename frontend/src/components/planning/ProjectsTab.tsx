"use client";

// 📚 Project list: the call brief and the regulations, standards and projects to cite.

import ProjectListPanel from "@/components/ProjectListPanel";
import { useWorkspace } from "@/lib/workspace";
import { usePlanning } from "./PlanningContext";

export default function ProjectsTab() {
  const { ws, isCall } = usePlanning();
  const { model } = useWorkspace();
  return (
    <ProjectListPanel key={ws.target} wsId={ws.id} target={ws.target} isCall={isCall} model={model} funded={ws.projects} />  // prettier-ignore
  );
}
