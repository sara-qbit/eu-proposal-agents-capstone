"use client";

// 📚 Project list: the call brief and the regulations, standards and projects to cite.

import ProjectListPanel from "@/components/ProjectListPanel";
import { usePlanning } from "./PlanningContext";

export default function ProjectsTab() {
  const { ws, isCall, model } = usePlanning();
  return (
    <ProjectListPanel key={ws.target} wsId={ws.id} target={ws.target} isCall={isCall} model={model} funded={ws.projects} />  // prettier-ignore
  );
}
