import re
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
from uuid import uuid4
import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
from app.config import settings
from app.schemas import AnalysisResult, DetectedKeyword, CodeWord

try:
    import anthropic
    ANTHROPIC_AVAILABLE = bool(settings.ANTHROPIC_API_KEY)
    if ANTHROPIC_AVAILABLE:
        anthropic_client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
except:
    ANTHROPIC_AVAILABLE = False

class DrugDetectionRAG:
    """RAG Pipeline with Fallback Mode"""
    
    def __init__(self):
        # Embedding model
        print("Loading embedding model...")
        self.embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
        
        # ChromaDB
        print("Initializing ChromaDB...")
        self.chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        
        # Collections
        self.slang_collection = self.chroma_client.get_or_create_collection(
            name="drug_slang_patterns",
            metadata={"hnsw:space": "cosine"}
        )
        
        self.messages_collection = self.chroma_client.get_or_create_collection(
            name="flagged_messages",
            metadata={"hnsw:space": "cosine"}
        )
        
        self.darkmarket_collection = self.chroma_client.get_or_create_collection(
            name="darkmarket_patterns",
            metadata={"hnsw:space": "cosine"}
        )
        
        # Drug categories and slang
        self.drug_categories = {
            'cocaine': ['snow', 'white', 'blow', 'coke', 'nose candy', 'yayo', 'flake', '❄️', '⛷️'],
            'heroin': ['h', 'smack', 'dope', 'junk', 'brown', 'tar', 'horse'],
            'cannabis': ['green', 'weed', 'bud', 'tree', 'grass', 'herb', '420', 'loud', 'pack', '🌿'],
            'methamphetamine': ['ice', 'crystal', 'glass', 'tina', 'crank', 'speed', 'shard'],
            'mdma': ['molly', 'ecstasy', 'x', 'rolls', 'beans', 'mandy'],
            'fentanyl': ['fetty', 'apache', 'china white', 'fire', 'friend'],
        }
        
        # Suspicious patterns (regex)
        self.patterns = {
            'pricing': r'[\$€£¥]\s*\d+|(\d+)\s*(dollars?|bucks?|euro|pound|k\b)',
            'quantity': r'\d+\s*(g\b|gram|oz|ounce|lb|pound|kg|kilo|zip)',
            'delivery': r'\b(deliver|shipped?|express|overnight|discreet|pack|drop|mail)',
            'contact': r'\b(dm|pm|whatsapp|telegram|wickr|signal|snap|snapchat|kik)',
            'urgency': r'\b(limited|hurry|fast|quick|asap|today\s+only|while\s+supply)',
            'quality': r'\b(pure|quality|premium|fire|top\s+shelf|grade\s*a|clean|tested)',
        }
        
        print(f"RAG Engine initialized. Anthropic API: {ANTHROPIC_AVAILABLE}")
    
    def preprocess(self, text: str) -> Dict[str, Any]:
        """Extract features from text"""
        text_lower = text.lower()
        
        features = {
            'cleaned_text': text,
            'has_price': bool(re.search(self.patterns['pricing'], text_lower)),
            'has_quantity': bool(re.search(self.patterns['quantity'], text_lower)),
            'has_delivery': bool(re.search(self.patterns['delivery'], text_lower)),
            'has_contact': bool(re.search(self.patterns['contact'], text_lower)),
            'has_urgency': bool(re.search(self.patterns['urgency'], text_lower)),
            'has_quality_claim': bool(re.search(self.patterns['quality'], text_lower)),
            'suspicious_words': [],
            'matched_patterns': []
        }
        
        # Detect drug slang
        for category, terms in self.drug_categories.items():
            for term in terms:
                pattern = r'\b' + re.escape(term) + r'\b' if term.isalnum() else re.escape(term)
                if re.search(pattern, text_lower):
                    features['suspicious_words'].append({
                        'word': term,
                        'category': category
                    })
        
        # Track matched patterns
        for pattern_name, pattern_regex in self.patterns.items():
            if re.search(pattern_regex, text_lower):
                features['matched_patterns'].append(pattern_name)
        
        return features
    
    def calculate_rule_based_score(self, features: Dict[str, Any]) -> int:
        """Fallback scoring when LLM unavailable"""
        score = 0
        
        # Suspicious words
        score += len(features['suspicious_words']) * 15
        
        # Pattern matches
        if features['has_price']: score += 20
        if features['has_quantity']: score += 15
        if features['has_delivery']: score += 10
        if features['has_contact']: score += 10
        if features['has_urgency']: score += 5
        if features['has_quality_claim']: score += 10
        
        # Combination bonus
        if features['has_price'] and features['has_quantity']: score += 15
        if features['has_contact'] and (features['has_price'] or features['has_quantity']): score += 20
        
        return min(100, score)
    
    def classify_by_score(self, score: int) -> str:
        """Classify based on risk score"""
        if score >= 80: return "high_risk_trafficking"
        if score >= 60: return "advertisement"
        if score >= 40: return "usage"
        if score >= 20: return "discussion"
        return "safe"
    
    async def retrieve_context(self, text: str, embedding: List[float]) -> Dict[str, Any]:
        """Retrieve from vector database"""
        context = {
            'similar_slang': [],
            'similar_messages': [],
            'darkmarket_patterns': []
        }
        
        try:
            # Query slang collection
            slang_results = self.slang_collection.query(
                query_embeddings=[embedding],
                n_results=5
            )
            if slang_results['documents'] and slang_results['documents'][0]:
                context['similar_slang'] = slang_results['documents'][0]
        except Exception as e:
            print(f"Slang retrieval error: {e}")
        
        try:
            # Query flagged messages
            message_results = self.messages_collection.query(
                query_embeddings=[embedding],
                n_results=3
            )
            if message_results['documents'] and message_results['documents'][0]:
                context['similar_messages'] = message_results['documents'][0]
        except Exception as e:
            print(f"Message retrieval error: {e}")
        
        return context
    
    def build_llm_prompt(self, text: str, features: Dict, context: Dict) -> str:
        """Build Claude prompt"""
        similar_slang = "\n".join([f"- {s}" for s in context['similar_slang'][:3]]) or "None"
        similar_msgs = "\n".join([f"- {m[:150]}..." for m in context['similar_messages']]) or "None"
        
        return f"""You are an expert AI assisting law enforcement in detecting illegal drug advertisements.

MESSAGE TO ANALYZE:
"{text}"

DETECTED FEATURES:
- Pricing indicators: {features['has_price']}
- Quantity terms: {features['has_quantity']}
- Delivery terms: {features['has_delivery']}
- Contact methods: {features['has_contact']}
- Urgency indicators: {features['has_urgency']}
- Quality claims: {features['has_quality_claim']}
- Suspicious words found: {len(features['suspicious_words'])}

SIMILAR KNOWN SLANG:
{similar_slang}

SIMILAR FLAGGED MESSAGES:
{similar_msgs}

Classify into: safe | discussion | usage | advertisement | high_risk_trafficking

Provide JSON output:
{{
  "classification": "category",
  "risk_score": 0-100,
  "confidence_score": 0.0-1.0,
  "detected_keywords": [{{"word": "term", "category": "type", "evidence": "explanation"}}],
  "code_words": [{{"term": "word", "likely_meaning": "interpretation", "confidence": "high/medium/low"}}],
  "suspicious_patterns": ["pattern1", "pattern2"],
  "explanation": "Brief explanation for officer",
  "recommendations": "Suggested next steps (detection/analysis only)"
}}

Respond with valid JSON only."""
    
    async def analyze_with_llm(self, prompt: str) -> Optional[Dict]:
        """Call Claude API"""
        if not ANTHROPIC_AVAILABLE:
            return None
        
        try:
            message = anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                temperature=0.3,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = message.content[0].text
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return json.loads(response_text)
        except Exception as e:
            print(f"LLM error: {e}")
            return None
    
    async def analyze_message(
        self, 
        content: str, 
        post_id: Optional[str] = None
    ) -> AnalysisResult:
        """Main analysis pipeline"""
        
        # Step 1: Preprocess
        features = self.preprocess(content)
        
        # Step 2: Embed
        embedding = self.embedder.encode(content).tolist()
        
        # Step 3: Retrieve context
        context = await self.retrieve_context(content, embedding)
        
        # Step 4: Try LLM analysis
        llm_result = None
        if ANTHROPIC_AVAILABLE:
            prompt = self.build_llm_prompt(content, features, context)
            llm_result = await self.analyze_with_llm(prompt)
        
        # Step 5: Build result (LLM or fallback)
        if llm_result:
            classification = llm_result.get('classification', 'safe')
            risk_score = min(100, max(0, llm_result.get('risk_score', 0)))
            confidence = llm_result.get('confidence_score', 0.5)
            detected_kw = [
                DetectedKeyword(**kw) for kw in llm_result.get('detected_keywords', [])
            ]
            code_words = [
                CodeWord(**cw) for cw in llm_result.get('code_words', [])
            ]
            patterns = llm_result.get('suspicious_patterns', [])
            explanation = llm_result.get('explanation', '')
            recommendations = llm_result.get('recommendations', '')
        else:
            # Fallback mode
            risk_score = self.calculate_rule_based_score(features)
            classification = self.classify_by_score(risk_score)
            confidence = 0.7
            detected_kw = [
                DetectedKeyword(
                    word=sw['word'],
                    category=sw['category'],
                    evidence=f"Matched known {sw['category']} slang term"
                )
                for sw in features['suspicious_words'][:5]
            ]
            code_words = []
            patterns = features['matched_patterns']
            explanation = f"Rule-based analysis detected {len(features['suspicious_words'])} suspicious terms and {len(patterns)} indicator patterns."
            recommendations = "Manual review recommended." if risk_score >= 60 else "Low priority for review."
        
        result = AnalysisResult(
            id=uuid4(),
            post_id=post_id,
            classification=classification,
            risk_score=risk_score,
            confidence_score=confidence,
            detected_keywords=detected_kw,
            code_words=code_words,
            suspicious_patterns=patterns,
            explanation=explanation,
            recommendations=recommendations,
            analyzed_at=datetime.utcnow()
        )
        
        # Step 6: Store high-risk in vector DB
        if risk_score >= 70:
            try:
                self.messages_collection.add(
                    documents=[content],
                    embeddings=[embedding],
                    metadatas=[{
                        'risk_score': risk_score,
                        'classification': classification,
                        'timestamp': datetime.utcnow().isoformat()
                    }],
                    ids=[str(uuid4())]
                )
            except Exception as e:
                print(f"Vector storage error: {e}")
        
        return result

# Global instance
rag_engine = DrugDetectionRAG()