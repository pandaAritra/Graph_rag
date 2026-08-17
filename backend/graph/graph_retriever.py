import os
import networkx as nx
from google import genai

class GraphRetriever:
    def __init__(self, graph_file: str):
        self.graph_file = graph_file
        self.G = nx.read_graphml(graph_file) if os.path.exists(graph_file) else nx.DiGraph()

        # Initialize Gemini Client (automatically reads GEMINI_API_KEY from environment)
        self.client = genai.Client()

    def get_whole_graph(self) -> dict:
        if self.G.number_of_nodes() == 0:
            return {"nodes": [], "links": []}
        return nx.node_link_data(self.G, edges="links")

    def _find_seed_node(self, query: str) -> str | None:
        query_lower = query.lower()
        for node in self.G.nodes:
            if node.lower() in query_lower:
                return node
        return None

    def query_graph_rag(self, query: str, k_hops: int = 2) -> dict:
        """
        1. Identifies seed entity from natural query.
        2. Gathers k-hop neighborhood facts.
        3. Prompts Gemini 2.5 Flash with the structured graph context.
        4. Returns the synthesized answer along with the traced visual graph.
        """
        seed_node = self._find_seed_node(query)

        # Fallback if no specific node name was found in query
        if not seed_node:
            nodes_sample = list(self.G.nodes)[:5]
            if not nodes_sample:
                return {
                    "answer": "The knowledge graph is currently empty. Please upload documents first.",
                    "nodes": [],
                    "links": []
                }
            seed_node = nodes_sample[0]

        # Extract 1 to 2-hop neighborhood around the seed node
        subgraph_nodes = list(
            nx.single_source_shortest_path_length(
                self.G.to_undirected(), seed_node, cutoff=k_hops
            ).keys()
        )[:6]

        subgraph = self.G.subgraph(subgraph_nodes)
        graph_data = nx.node_link_data(subgraph, edges="links")

        # Linearize facts for prompt
        facts = []
        for link in graph_data.get("links", []):
            src = link.get("source")
            tgt = link.get("target")
            rel = link.get("relation", "relates to")
            evidence = link.get("evidence", "")
            facts.append(f"- {src} -> [{rel}] -> {tgt} (Evidence: {evidence})")

        facts_context = "\n".join(facts) if facts else "No direct relationships found."

        system_instruction = (
            "You are a concise AI assistant answering questions strictly based on the "
            "provided Knowledge Graph relationships. Keep your answer factual and direct."
        )

        user_prompt = f"""User Question: {query}

Retrieved Knowledge Graph Facts:
{facts_context}

Answer the question based on the retrieved facts above:"""

        try:
            response = self.client.models.generate_content(
                model="gemini-3.5-flash",
                contents=user_prompt,
                config={
                    "system_instruction": system_instruction,
                    "temperature": 0.2,
                }
            )
            answer = response.text
        except Exception as e:
            answer = f"Error calling Gemini API: {str(e)}"

        return {
            "answer": answer,
            "seed_entity": seed_node,
            "total_nodes": len(graph_data.get("nodes", [])),
            "nodes": graph_data.get("nodes", []),
            "links": graph_data.get("links", [])
        }