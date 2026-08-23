import json
import networkx as nx
import os

def check_match(truth, u, v, data):
    # Lowercase everything for a fairer semantic match
    t_ent1 = truth["ent1"].lower()
    t_ent2 = truth["ent2"].lower()
    t_rel = truth["relation"].lower()
    
    u_lower = str(u).lower()
    v_lower = str(v).lower()
    rel_lower = str(data.get("relation", "")).lower()
    
    # Allow substrings either way (e.g., 'Google' in 'Google Inc.' or 'electric vehicles' in 'vehicles')
    ent1_match = t_ent1 in u_lower or u_lower in t_ent1
    ent2_match = t_ent2 in v_lower or v_lower in t_ent2
    rel_match = t_rel in rel_lower or rel_lower in t_rel
    
    return ent1_match and ent2_match and rel_match

def benchmark_graph(graph_file, ground_truth):
    if not os.path.exists(graph_file):
        print(f"Graph file not found: {graph_file}")
        return 0, 0
    
    G = nx.read_graphml(graph_file)
    matches = 0
    total = len(ground_truth)
    
    for truth in ground_truth:
        found = False
        for u, v, data in G.edges(data=True):
            if check_match(truth, u, v, data):
                found = True
                break
        if found:
            matches += 1
            
    accuracy = (matches / total) * 100 if total > 0 else 0
    return matches, accuracy

def run_benchmark_metrics():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    gt_file = os.path.join(base_dir, "ground_truth.json")
    
    with open(gt_file, "r", encoding="utf-8") as f:
        ground_truth = json.load(f)
        
    local_graph = os.path.join(base_dir, "knowledge_graph.graphml")
    online_graph = os.path.join(base_dir, "knowledge_graph_online.graphml")
    
    local_matches, local_acc = benchmark_graph(local_graph, ground_truth)
    online_matches, online_acc = benchmark_graph(online_graph, ground_truth)
    
    G_local = nx.read_graphml(local_graph) if os.path.exists(local_graph) else nx.DiGraph()
    G_online = nx.read_graphml(online_graph) if os.path.exists(online_graph) else nx.DiGraph()

    local_nodes = G_local.number_of_nodes()
    local_edges = G_local.number_of_edges()
    local_density = round(local_edges / local_nodes, 2) if local_nodes > 0 else 0.0
    local_degree = round((2 * local_edges) / local_nodes, 2) if local_nodes > 0 else 0.0

    online_nodes = G_online.number_of_nodes()
    online_edges = G_online.number_of_edges()
    online_density = round(online_edges / online_nodes, 2) if online_nodes > 0 else 0.0
    online_degree = round((2 * online_edges) / online_nodes, 2) if online_nodes > 0 else 0.0

    return {
        "total_truth": len(ground_truth),
        "local": {
            "matches": local_matches, 
            "accuracy": local_acc,
            "nodes": local_nodes,
            "edges": local_edges,
            "density": local_density,
            "avg_degree": local_degree
        },
        "online": {
            "matches": online_matches, 
            "accuracy": online_acc,
            "nodes": online_nodes,
            "edges": online_edges,
            "density": online_density,
            "avg_degree": online_degree
        }
    }

def main():
    metrics = run_benchmark_metrics()
    print("=" * 40)
    print("GraphRAG Benchmarking (Relations Only)")
    print("=" * 40)
    print(f"[Local NLP - spaCy]    Matches: {metrics['local']['matches']}/{metrics['total_truth']} | Accuracy: {metrics['local']['accuracy']:.2f}%")
    print(f"[Online LLM - Gemini]  Matches: {metrics['online']['matches']}/{metrics['total_truth']} | Accuracy: {metrics['online']['accuracy']:.2f}%")
    print("=" * 40)

if __name__ == "__main__":
    main()
