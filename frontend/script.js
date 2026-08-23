const API_BASE = "http://localhost:8000";
let network = null;
let rawGraphData = { nodes: [], links: [] };
let statusInterval = null;

async function fetchWholeGraph(retries = 5) {
  try {
    const gType = document.getElementById("graphType") ? document.getElementById("graphType").value : "local";
    document.getElementById("queryStatus").innerText = "Loading full graph...";
    const res = await fetch(`${API_BASE}/graph?graph_type=${gType}`);
    if (!res.ok) throw new Error("Backend not ready");
    const data = await res.json();
    rawGraphData = data;
    renderGraph(data.nodes, data.links);
    document.getElementById("queryStatus").innerText = `Loaded ${data.nodes.length} nodes.`;
  } catch (err) {
    if (retries > 0) {
      document.getElementById("queryStatus").innerText = `Waiting for backend to start... (${retries} retries left)`;
      setTimeout(() => fetchWholeGraph(retries - 1), 2000);
    } else {
      document.getElementById("queryStatus").innerText = "Backend connection error. Please ensure backend is running.";
    }
  }
}

async function queryGraph() {
  const queryText = document.getElementById("queryEntity").value.trim();
  const gType = document.getElementById("graphType") ? document.getElementById("graphType").value : "local";
  if (!queryText) return;

  const statusEl = document.getElementById("queryStatus");
  const responseBox = document.getElementById("aiResponseBox");
  const answerText = document.getElementById("aiAnswerText");

  statusEl.innerText = "Querying Graph & Gemini LLM...";
  statusEl.classList.add("loading");
  responseBox.style.display = "none";

  try {
    const res = await fetch(`${API_BASE}/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: queryText, k_hops: 2, graph_type: gType })
    });
    const data = await res.json();

    statusEl.classList.remove("loading");
    responseBox.style.display = "block";
    answerText.innerText = data.answer;
    statusEl.innerText = `Retrieved ${data.total_nodes} nodes as context.`;

    if (data.nodes && data.nodes.length > 0) {
      highlightSubgraph(data.nodes, data.links, data.seed_entity || data.nodes[0].id);
    }
  } catch (err) {
    statusEl.classList.remove("loading");
    statusEl.innerText = "Query failed.";
  }
}

async function uploadFiles() {
  const input = document.getElementById("fileInput");
  if (input.files.length === 0) return alert("Select at least 1 file.");

  const formData = new FormData();
  for (let i = 0; i < input.files.length; i++) {
    formData.append("files", input.files[i]);
  }

  const uploadStatus = document.getElementById("uploadStatus");
  uploadStatus.innerText = "Building graph...";
  uploadStatus.classList.add("loading");
  
  try {
    const res = await fetch(`${API_BASE}/documents`, {
      method: "POST",
      body: formData
    });
    const result = await res.json();
    uploadStatus.innerText = `Local Graph Built (${result.local_nodes} nodes). Online Graph building in background...`;
    
    fetchWholeGraph();
    
    if (statusInterval) clearInterval(statusInterval);
    statusInterval = setInterval(checkStatus, 3000);
  } catch (err) {
    uploadStatus.classList.remove("loading");
    uploadStatus.innerText = "Upload failed.";
  }
}

async function checkStatus() {
  try {
    const res = await fetch(`${API_BASE}/status`);
    const data = await res.json();
    const uploadStatus = document.getElementById("uploadStatus");
    
    if (data.online_build_status === "complete") {
      uploadStatus.innerText = `Online Graph Build Complete! (${data.nodes} nodes, ${data.edges} edges)`;
      uploadStatus.classList.remove("loading");
      clearInterval(statusInterval);
      if (document.getElementById("graphType").value === "online") {
        fetchWholeGraph();
      }
    } else if (data.online_build_status === "error") {
      uploadStatus.innerText = "Online Graph Build Failed.";
      uploadStatus.classList.remove("loading");
      clearInterval(statusInterval);
    }
  } catch (err) {
    console.error("Status check failed", err);
  }
}

function renderGraph(nodesData, linksData) {
  const container = document.getElementById("network");

  const nodes = new vis.DataSet(
    nodesData.map(n => ({
      id: n.id,
      label: n.id,
      color: { background: "#0284c7", border: "#38bdf8" },
      font: { color: "#ffffff", size: 14 },
      shape: "box",
      margin: 10,
      original: n
    }))
  );

  const edges = new vis.DataSet(
    linksData.map(l => ({
      from: l.source,
      to: l.target,
      label: l.relation || "",
      arrows: "to",
      color: { color: "#64748b", highlight: "#38bdf8" },
      font: { color: "#94a3b8", size: 11, align: "middle" },
      original: l
    }))
  );

  const options = {
    physics: {
      stabilization: true,
      barnesHut: { gravitationalConstant: -3000, springLength: 120 }
    },
    interaction: { hover: true }
  };

  network = new vis.Network(container, { nodes, edges }, options);

  network.on("click", function (params) {
    if (params.nodes.length > 0) {
      showNodeInspector(nodes.get(params.nodes[0]));
    } else if (params.edges.length > 0) {
      showEdgeInspector(edges.get(params.edges[0]));
    } else {
      closeInspector();
    }
  });
}

function highlightSubgraph(activeNodes, activeLinks, rootEntity) {
  const activeNodeIds = new Set(activeNodes.map(n => n.id));
  const activeLinkPairs = new Set(activeLinks.map(l => `${l.source}->${l.target}`));

  const nodes = new vis.DataSet(
    rawGraphData.nodes.map(n => {
      const isActive = activeNodeIds.has(n.id);
      const isRoot = n.id.toLowerCase() === (rootEntity || "").toLowerCase();
      return {
        id: n.id,
        label: n.id,
        color: isRoot 
          ? { background: "#e11d48", border: "#fda4af" }
          : isActive 
            ? { background: "#0284c7", border: "#38bdf8" }
            : { background: "#1e293b", border: "#334155" },
        font: { color: isActive ? "#ffffff" : "#475569" },
        shape: "box",
        margin: 10,
        original: n
      };
    })
  );

  const edges = new vis.DataSet(
    rawGraphData.links.map(l => {
      const isActive = activeLinkPairs.has(`${l.source}->${l.target}`);
      return {
        from: l.source,
        to: l.target,
        label: l.relation || "",
        arrows: "to",
        color: { color: isActive ? "#38bdf8" : "#1e293b" },
        font: { color: isActive ? "#cbd5e1" : "transparent" },
        width: isActive ? 2 : 1,
        original: l
      };
    })
  );

  network.setData({ nodes, edges });
  if (rootEntity) network.focus(rootEntity, { scale: 1.2, animation: true });
}

function showNodeInspector(node) {
  document.getElementById("inspectTitle").innerText = `Entity: ${node.label}`;
  document.getElementById("inspectContent").innerHTML = `
    <span class="badge">Node</span>
    <p><b>ID:</b> ${node.id}</p>
  `;
  const inspector = document.getElementById("inspector");
  inspector.style.display = "block";
  // Reset animation
  inspector.style.animation = 'none';
  inspector.offsetHeight; /* trigger reflow */
  inspector.style.animation = null; 
}

function showEdgeInspector(edge) {
  const meta = edge.original;
  document.getElementById("inspectTitle").innerText = `Relation: ${edge.label}`;
  document.getElementById("inspectContent").innerHTML = `
    <span class="badge">Edge (Relation)</span>
    <p><b>From:</b> ${edge.from}</p>
    <p><b>To:</b> ${edge.to}</p>
    <p><b>Source Doc:</b> ${meta.source_doc || "N/A"}</p>
    <p><b>Evidence:</b> <em>"${meta.evidence || "Extracted via NLP"}"</em></p>
  `;
  const inspector = document.getElementById("inspector");
  inspector.style.display = "block";
  // Reset animation
  inspector.style.animation = 'none';
  inspector.offsetHeight; /* trigger reflow */
  inspector.style.animation = null; 
}

function closeInspector() {
  document.getElementById("inspector").style.display = "none";
}

async function runBenchmark() {
  const panel = document.getElementById("benchmark-panel");
  panel.classList.add("show");
  document.getElementById("benchmark-content").innerHTML = "Running benchmark... This may take a moment.";
  
  try {
    const res = await fetch(`${API_BASE}/benchmark`);
    const data = await res.json();
    
    document.getElementById("benchmark-content").innerHTML = `
      <div style="margin-bottom:20px; animation: slideInFade 0.4s ease-out forwards;">
        <h3 style="color:#f8fafc; font-size:1rem; margin-bottom:8px;">Local NLP (spaCy)</h3>
        <p style="color:#94a3b8; font-size:0.9rem;">Accuracy: <strong style="color:#10b981;">${data.local.accuracy.toFixed(1)}%</strong> (${data.local.matches}/${data.total_truth} matched cases)</p>
        <p style="color:#94a3b8; font-size:0.9rem;">Total Nodes: ${data.local.nodes}</p>
        <p style="color:#94a3b8; font-size:0.9rem;">Total Edges: ${data.local.edges}</p>
        <p style="color:#94a3b8; font-size:0.9rem;">Extraction Density (Edges/Nodes): ${data.local.density}</p>
        <p style="color:#94a3b8; font-size:0.9rem;">Average Node Degree: ${data.local.avg_degree}</p>
      </div>
      <div style="margin-bottom:20px; animation: slideInFade 0.4s ease-out 0.1s forwards; opacity: 0;">
        <h3 style="color:#f8fafc; font-size:1rem; margin-bottom:8px;">Online LLM (Gemini)</h3>
        <p style="color:#94a3b8; font-size:0.9rem;">Accuracy: <strong style="color:#10b981;">${data.online.accuracy.toFixed(1)}%</strong> (${data.online.matches}/${data.total_truth} matched cases)</p>
        <p style="color:#94a3b8; font-size:0.9rem;">Total Nodes: ${data.online.nodes}</p>
        <p style="color:#94a3b8; font-size:0.9rem;">Total Edges: ${data.online.edges}</p>
        <p style="color:#94a3b8; font-size:0.9rem;">Extraction Density (Edges/Nodes): ${data.online.density}</p>
        <p style="color:#94a3b8; font-size:0.9rem;">Average Node Degree: ${data.online.avg_degree}</p>
      </div>
    `;
  } catch (err) {
    document.getElementById("benchmark-content").innerHTML = "<span style='color:#ef4444;'>Failed to run benchmark. Backend might be down.</span>";
  }
}

function closeBenchmark() {
  document.getElementById("benchmark-panel").classList.remove("show");
}

window.onload = fetchWholeGraph;
