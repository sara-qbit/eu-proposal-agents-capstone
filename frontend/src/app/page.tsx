import ModelSelector from "@/components/ModelSelector";
import OverviewView from "@/views/OverviewView";

export default function OverviewPage() {
  return (
    <div style={{ display: "flex", flexWrap: "wrap", flex: 1 }}>
      <main style={{ flex: "999 1 560px", minWidth: 0, padding: "16px 32px 64px" }}>
        <div style={{ marginBottom: "24px" }}>
          <ModelSelector />
        </div>
        <OverviewView v={{}} />
      </main>
    </div>
  );
}
