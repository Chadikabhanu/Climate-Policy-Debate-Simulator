import requests
import json
import os
from typing import List, Dict, Any
from datetime import datetime, timezone
import re


class DebateAgent:
    """AI agent for participating in climate policy debates."""
    
    def __init__(self, country: str, rag_service, llm_base_url: str, llm_model: str):
        """Initialize a debate agent."""
        self.country = country
        self.rag_service = rag_service
        self.llm_base_url = llm_base_url
        self.llm_model = llm_model
    
    def generate_response(
        self,
        topic: str,
        debate_history: List[Dict[str, Any]],
        round_number: int
    ) -> Dict[str, Any]:
        """Generate a response for the agent's turn."""
        
        # Retrieve relevant policy information
        policy_context = self.rag_service.retrieve(
            query=f"{topic}. {' '.join([msg['message'] for msg in debate_history[-3:]])}",
            country=self.country.lower(),
            top_k=3
        )
        
        # Construct the prompt
        prompt = self._construct_prompt(topic, debate_history, policy_context, round_number)
        
        # Call the LLM
        try:
            message_content = self._call_llm(prompt)
        except Exception as e:
            message_content = f"Error generating response: {str(e)}"
        
        # Extract stance from response
        stance = self._extract_stance(message_content)
        
        # Return message object
        return {
            "round": round_number,
            "agent": self.country,
            "message": message_content,
            "stance": stance,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    def _construct_prompt(
        self,
        topic: str,
        debate_history: List[Dict[str, Any]],
        policy_context: List[str],
        round_number: int
    ) -> str:
        """Construct a structured prompt for the agent."""
        
        # Format debate history
        history_text = ""
        if debate_history:
            history_text = "Debate history so far:\n"
            for msg in debate_history[-5:]:  # Last 5 messages for context
                history_text += f"- {msg['agent']}: {msg['message']}\n"
        
        # Format policy context
        policy_text = "Your country's official policy points:\n"
        for point in policy_context:
            policy_text += f"- {point}\n"
        
        prompt = f"""You are the debate representative for {self.country}.

Topic: {topic}
Round: {round_number}

{history_text}

{policy_text}

Your response must:
1. Be grounded in your country's official policy as shown above
2. Directly address the topic and engage with previous speakers
3. Be a single paragraph (4-6 sentences)
4. End with your stance in this format: "My stance: [supportive/opposed/neutral]"

Generate your response now:"""
        
        return prompt
    
    def _call_llm(self, prompt: str) -> str:
        """Call the LLM to generate a response."""
        
        url = f"{self.llm_base_url}/api/generate"
        
        payload = {
            "model": self.llm_model,
            "prompt": prompt,
            "stream": False,
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        try:
            response = requests.post(url, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            return result.get("response", "").strip()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to call LLM: {str(e)}")
    
    def _extract_stance(self, message: str) -> str:
        """Extract the stance from the message."""
        message_lower = message.lower()
        
        # Look for explicit stance declarations
        if "my stance: supportive" in message_lower or "stance: supportive" in message_lower:
            return "supportive"
        elif "my stance: opposed" in message_lower or "stance: opposed" in message_lower:
            return "opposed"
        elif "my stance: neutral" in message_lower or "stance: neutral" in message_lower:
            return "neutral"
        
        # Fallback: infer from content
        if any(word in message_lower for word in ["support", "agree", "favor", "endorse"]):
            return "supportive"
        elif any(word in message_lower for word in ["oppose", "disagree", "reject", "against"]):
            return "opposed"
        else:
            return "neutral"
