"""
config.py — All constants, weights, thresholds, skill taxonomy, company lists.

Central configuration for the Redrob Candidate Ranking System targeting
the Senior AI Engineer (Ranking/Retrieval/Matching) role.
"""

# ---------------------------------------------------------------------------
# Job Description (verbatim reference)
# ---------------------------------------------------------------------------
JD_TEXT = """
Senior AI Engineer — Ranking, Retrieval & Matching Systems

Location: Noida / Pune (India preferred)
Experience: 5–9 years (sweet spot 6–8)

Core Responsibilities:
- Design and maintain production ranking / retrieval / matching pipelines
- Build and optimize embeddings-based search using sentence-transformers, BGE, E5
- Deploy and operate vector databases (Pinecone, Weaviate, Qdrant, Milvus, FAISS, Elasticsearch)
- Develop evaluation frameworks (NDCG, MRR, MAP, A/B testing)
- Strong Python, production ML, NLP/IR foundations

Nice-to-Have:
- LLM fine-tuning (LoRA, QLoRA, PEFT)
- Learning-to-rank (LambdaMART, XGBoost ranker)
- HR-tech / talent-matching domain experience

Disqualifiers:
- Pure consulting career (TCS/Infosys/Wipro/Accenture/Cognizant/Capgemini only)
- Keyword stuffers
- Pure research with zero production experience
- CV/speech/robotics-only background
- Title-chasers switching every 1.5 years
"""

# ---------------------------------------------------------------------------
# Scoring Weights  (must sum to 1.0)
# ---------------------------------------------------------------------------
SCORING_WEIGHTS = {
    "career":     0.30,
    "skills":     0.25,
    "behavioral": 0.20,
    "experience": 0.15,
    "education":  0.05,
    "logistics":  0.05,
}
assert abs(sum(SCORING_WEIGHTS.values()) - 1.0) < 1e-9, "Weights must sum to 1.0"

# ---------------------------------------------------------------------------
# Must-Have Skills  (canonical lowercase names)
# ---------------------------------------------------------------------------
MUST_HAVE_SKILLS = [
    "embeddings",
    "sentence-transformers",
    "vector database",
    "python",
    "ndcg",
    "mrr",
    "map",
    "a/b testing",
    "nlp",
    "information retrieval",
    "ranking",
    "search",
    "retrieval",
    "matching",
    "faiss",
    "pinecone",
    "weaviate",
    "qdrant",
    "milvus",
    "elasticsearch",
    "bge",
    "e5",
    "machine learning",
    "deep learning",
    "pytorch",
    "tensorflow",
    "recommendation systems",
    "transformers",
]

# ---------------------------------------------------------------------------
# Nice-to-Have Skills
# ---------------------------------------------------------------------------
NICE_TO_HAVE_SKILLS = [
    "lora",
    "qlora",
    "peft",
    "learning-to-rank",
    "lambdamart",
    "xgboost",
    "lightgbm",
    "hr-tech",
    "talent matching",
    "llm fine-tuning",
    "rag",
    "langchain",
    "llamaindex",
    "prompt engineering",
    "mlops",
    "kubernetes",
    "docker",
    "aws sagemaker",
    "gcp vertex ai",
    "data engineering",
    "spark",
    "airflow",
]

# ---------------------------------------------------------------------------
# Skill Synonyms  (variation -> canonical)
# ---------------------------------------------------------------------------
SKILL_SYNONYMS = {
    # Embeddings family
    "word embeddings": "embeddings",
    "word2vec": "embeddings",
    "glove": "embeddings",
    "fasttext": "embeddings",
    "text embeddings": "embeddings",
    "embedding models": "embeddings",
    "dense retrieval": "embeddings",
    "semantic embeddings": "embeddings",
    "sentence embeddings": "embeddings",
    "sentence transformers": "sentence-transformers",
    "sbert": "sentence-transformers",
    "sentence-bert": "sentence-transformers",
    "sentencetransformers": "sentence-transformers",
    "bi-encoder": "sentence-transformers",
    "bi encoder": "sentence-transformers",
    "bge embeddings": "bge",
    "bge-large": "bge",
    "bge-base": "bge",
    "baai bge": "bge",
    "e5 embeddings": "e5",
    "e5-large": "e5",
    "e5-base": "e5",
    "intfloat e5": "e5",
    # Vector DBs
    "vector database": "vector database",
    "vector db": "vector database",
    "vector store": "vector database",
    "vector search": "vector database",
    "ann search": "vector database",
    "approximate nearest neighbor": "vector database",
    "hnsw": "vector database",
    "pinecone db": "pinecone",
    "weaviate db": "weaviate",
    "qdrant db": "qdrant",
    "milvus db": "milvus",
    "elastic search": "elasticsearch",
    "elastic": "elasticsearch",
    "opensearch": "elasticsearch",
    "lucene": "elasticsearch",
    "solr": "elasticsearch",
    # Python
    "python3": "python",
    "python 3": "python",
    "cpython": "python",
    # Evaluation
    "normalized discounted cumulative gain": "ndcg",
    "mean reciprocal rank": "mrr",
    "mean average precision": "map",
    "ab testing": "a/b testing",
    "a-b testing": "a/b testing",
    "split testing": "a/b testing",
    "online experiments": "a/b testing",
    "evaluation metrics": "ndcg",
    "ranking metrics": "ndcg",
    "offline evaluation": "ndcg",
    "ir evaluation": "ndcg",
    # NLP / IR
    "natural language processing": "nlp",
    "text mining": "nlp",
    "text analytics": "nlp",
    "computational linguistics": "nlp",
    "ir": "information retrieval",
    "info retrieval": "information retrieval",
    "search engine": "search",
    "search systems": "search",
    "full text search": "search",
    "search relevance": "search",
    "search ranking": "ranking",
    "relevance ranking": "ranking",
    "learning to rank": "learning-to-rank",
    "ltr": "learning-to-rank",
    "lambdarank": "learning-to-rank",
    "ranknet": "learning-to-rank",
    "listnet": "learning-to-rank",
    "candidate matching": "matching",
    "entity matching": "matching",
    "resume matching": "matching",
    "job matching": "matching",
    "semantic search": "search",
    "neural search": "search",
    "hybrid search": "search",
    "retrieval augmented generation": "rag",
    "retrieval-augmented generation": "rag",
    # ML / DL
    "ml": "machine learning",
    "machine-learning": "machine learning",
    "supervised learning": "machine learning",
    "unsupervised learning": "machine learning",
    "dl": "deep learning",
    "deep-learning": "deep learning",
    "neural networks": "deep learning",
    "neural network": "deep learning",
    "cnn": "deep learning",
    "rnn": "deep learning",
    "lstm": "deep learning",
    "attention mechanism": "deep learning",
    "transformer": "transformers",
    "transformer models": "transformers",
    "huggingface": "transformers",
    "hugging face": "transformers",
    "hf transformers": "transformers",
    "bert": "transformers",
    "gpt": "transformers",
    "t5": "transformers",
    "llm": "transformers",
    "large language model": "transformers",
    "large language models": "transformers",
    "generative ai": "transformers",
    "gen ai": "transformers",
    # Frameworks
    "torch": "pytorch",
    "py-torch": "pytorch",
    "tf": "tensorflow",
    "keras": "tensorflow",
    "tf2": "tensorflow",
    # Reco systems
    "recommendation system": "recommendation systems",
    "recommender system": "recommendation systems",
    "recommender systems": "recommendation systems",
    "collaborative filtering": "recommendation systems",
    "content based filtering": "recommendation systems",
    "recsys": "recommendation systems",
    # Nice-to-have synonyms
    "low-rank adaptation": "lora",
    "quantized lora": "qlora",
    "parameter efficient fine tuning": "peft",
    "parameter-efficient fine-tuning": "peft",
    "adapter tuning": "peft",
    "fine tuning": "llm fine-tuning",
    "fine-tuning": "llm fine-tuning",
    "finetuning": "llm fine-tuning",
    "model fine tuning": "llm fine-tuning",
    "llm finetuning": "llm fine-tuning",
    "xgb": "xgboost",
    "gradient boosting": "xgboost",
    "gbm": "xgboost",
    "lgbm": "lightgbm",
    "light gbm": "lightgbm",
    "catboost": "xgboost",
    "lang chain": "langchain",
    "llama index": "llamaindex",
    "llama-index": "llamaindex",
    "prompt tuning": "prompt engineering",
    "prompt design": "prompt engineering",
    "ml ops": "mlops",
    "ml engineering": "mlops",
    "model deployment": "mlops",
    "model serving": "mlops",
    "k8s": "kubernetes",
    "container orchestration": "kubernetes",
    "containerization": "docker",
    "sagemaker": "aws sagemaker",
    "vertex ai": "gcp vertex ai",
    "apache spark": "spark",
    "pyspark": "spark",
    "apache airflow": "airflow",
}

# ---------------------------------------------------------------------------
# Consulting / Service Companies (disqualifier if *entire* career)
# ---------------------------------------------------------------------------
CONSULTING_COMPANIES = {
    "tcs", "tata consultancy services", "tata consultancy",
    "infosys", "infosys limited", "infosys ltd",
    "wipro", "wipro limited", "wipro ltd", "wipro technologies",
    "accenture", "accenture india", "accenture solutions",
    "cognizant", "cognizant technology solutions", "cognizant technology", "cts",
    "capgemini", "capgemini india", "capgemini technology services",
    "hcl", "hcl technologies", "hcl tech",
    "tech mahindra", "techmahindra",
    "mindtree", "ltimindtree", "lti",
    "mphasis",
    "l&t infotech", "larsen & toubro infotech",
    "hexaware", "hexaware technologies",
    "cyient",
    "persistent systems", "persistent",
    "zensar", "zensar technologies",
    "birlasoft",
    "niit technologies", "niit",
    "virtusa",
    "ust global", "ust",
    "mu sigma", "musigma",
    "deloitte", "deloitte consulting",
    "ey", "ernst & young", "ernst and young",
    "kpmg",
    "pwc", "pricewaterhousecoopers",
    "ibm", "ibm india", "ibm consulting",
}

# ---------------------------------------------------------------------------
# Product Company Indicators (partial match against company name)
# ---------------------------------------------------------------------------
PRODUCT_COMPANY_INDICATORS = [
    "google", "meta", "facebook", "microsoft", "amazon", "apple", "netflix",
    "uber", "airbnb", "spotify", "stripe", "twitter", "x corp",
    "linkedin", "salesforce", "adobe", "nvidia", "intel", "qualcomm",
    "flipkart", "swiggy", "zomato", "ola", "cred", "meesho", "razorpay",
    "phonepe", "paytm", "byju", "unacademy", "zerodha", "groww",
    "freshworks", "zoho", "postman", "browserstack", "hasura",
    "atlassian", "notion", "figma", "canva", "datadog", "snowflake",
    "databricks", "elastic", "mongodb", "confluent", "hashicorp",
    "openai", "anthropic", "cohere", "hugging face", "stability ai",
    "redrob",
    "sharechat", "dream11", "mpl", "nykaa", "lenskart", "urban company",
    "dunzo", "rapido", "pharmeasy", "healthkart", "practo", "cure.fit",
    "vedantu", "upgrad", "scaler", "coding ninjas",
    "tower research", "de shaw", "goldman sachs", "morgan stanley",
    "jpmorgan", "jp morgan",
]

# ---------------------------------------------------------------------------
# Title Keywords
# ---------------------------------------------------------------------------
STRONG_TITLE_KEYWORDS = [
    "ai engineer", "ml engineer", "machine learning engineer",
    "data scientist", "research engineer", "applied scientist",
    "nlp engineer", "search engineer", "ranking engineer",
    "recommendation engineer", "retrieval engineer", "matching engineer",
    "deep learning engineer", "ai/ml engineer", "ml/ai engineer",
    "senior ai engineer", "senior ml engineer", "staff ml engineer",
    "principal ml engineer", "lead ai engineer", "lead ml engineer",
    "senior data scientist", "lead data scientist",
    "applied ml engineer", "mlops engineer",
    "ai developer", "ml developer",
    "senior machine learning engineer",
    "machine learning scientist", "research scientist",
    "ai researcher", "ml researcher",
]

WEAK_TITLE_KEYWORDS = [
    "software engineer", "backend engineer", "full stack",
    "data engineer", "data analyst", "analytics",
    "devops", "sre", "platform engineer",
    "product manager", "project manager", "engineering manager",
    "architect", "solutions architect", "technical architect",
    "consultant", "technology consultant", "associate consultant",
    "business analyst", "qa engineer", "test engineer",
    "frontend engineer", "ios developer", "android developer",
    "manager", "director", "vp", "cto", "chief",
]

# Title keywords that signal irrelevant specialisation or non-technical roles
IRRELEVANT_TITLE_KEYWORDS = [
    "computer vision", "cv engineer", "image processing",
    "speech", "asr", "tts", "voice",
    "robotics", "autonomous", "self-driving",
    "embedded", "firmware", "hardware",
    "security", "cybersecurity", "penetration",
    "network engineer", "system administrator",
    "graphic designer", "ui designer", "ux designer",
    # Non-technical roles (keyword-stuffer traps in dataset)
    "accountant", "accounting", "auditor",
    "marketing manager", "marketing executive", "marketing coordinator",
    "hr manager", "hr executive", "human resource",
    "sales executive", "sales manager", "sales representative",
    "customer support", "customer service", "support executive",
    "content writer", "content manager", "copywriter",
    "civil engineer", "mechanical engineer", "chemical engineer",
    "electrical engineer",  # unless EE with ML (handled separately)
    "teacher", "professor", "lecturer",
    "financial analyst", "finance manager", "investment",
    "operations manager", "operations executive",
    "supply chain", "logistics manager", "warehouse",
    "legal", "lawyer", "advocate",
    "doctor", "physician", "nurse",
    "chef", "cook", "hospitality",
    "real estate", "property",
]

# ---------------------------------------------------------------------------
# Career Description Keywords (evidence of relevant work)
# ---------------------------------------------------------------------------
RELEVANT_CAREER_KEYWORDS = [
    "ranking", "retrieval", "search", "recommendation", "matching",
    "embeddings", "vector", "faiss", "pinecone", "weaviate", "qdrant",
    "milvus", "elasticsearch", "semantic search", "neural search",
    "nlp", "natural language", "text", "information retrieval",
    "ndcg", "mrr", "map", "evaluation", "a/b test",
    "sentence-transformers", "transformers", "bert", "gpt",
    "machine learning", "deep learning", "ml pipeline",
    "model training", "model serving", "model deployment",
    "feature engineering", "feature store",
    "production ml", "ml system", "ml infrastructure",
    "data pipeline", "etl", "data processing",
    "python", "pytorch", "tensorflow",
    "learning to rank", "ltr", "xgboost", "lightgbm",
    "fine-tuning", "fine tuning", "lora", "qlora", "peft",
    "rag", "retrieval augmented", "langchain",
    "candidate ranking", "job matching", "talent",
    "recsys", "collaborative filtering",
]

# ---------------------------------------------------------------------------
# Industry Relevance
# ---------------------------------------------------------------------------
STRONG_INDUSTRIES = {
    "software", "technology", "internet", "information technology",
    "artificial intelligence", "machine learning", "ai/ml",
    "data analytics", "big data", "cloud computing",
    "e-commerce", "fintech", "edtech", "healthtech",
    "saas", "platform", "marketplace",
    "search", "advertising", "ad tech",
}

MODERATE_INDUSTRIES = {
    "financial services", "banking", "insurance",
    "telecommunications", "media", "entertainment",
    "consulting", "professional services",
    "healthcare", "pharmaceutical",
    "retail", "consumer goods",
    "automotive", "transportation",
}

WEAK_INDUSTRIES = {
    "manufacturing", "construction", "real estate",
    "agriculture", "mining", "oil & gas", "energy",
    "government", "defense", "military",
    "non-profit", "ngo", "education",
    "hospitality", "food & beverage",
    "textiles", "paper products", "chemicals",
    "logistics", "supply chain", "warehousing",
}

# ---------------------------------------------------------------------------
# Location
# ---------------------------------------------------------------------------
INDIA_CITIES = {
    "mumbai", "delhi", "bangalore", "bengaluru", "hyderabad", "chennai",
    "kolkata", "pune", "ahmedabad", "jaipur", "lucknow", "kanpur",
    "nagpur", "indore", "bhopal", "patna", "vadodara", "gurgaon",
    "gurugram", "noida", "greater noida", "ghaziabad", "faridabad",
    "navi mumbai", "thane", "coimbatore", "kochi", "cochin",
    "thiruvananthapuram", "trivandrum", "visakhapatnam", "vizag",
    "chandigarh", "mysore", "mysuru", "mangalore", "mangaluru",
    "new delhi", "delhi ncr", "ncr",
}

PREFERRED_CITIES = {
    "noida", "greater noida", "pune", "delhi", "new delhi",
    "delhi ncr", "ncr", "gurgaon", "gurugram", "ghaziabad", "faridabad",
}

GOOD_CITIES = {
    "bangalore", "bengaluru", "hyderabad", "mumbai", "chennai",
    "navi mumbai", "thane",
}

INDIA_COUNTRY_VARIANTS = {
    "india", "in", "ind", "bharat",
}

# ---------------------------------------------------------------------------
# Notice Period Thresholds (days -> score)
# ---------------------------------------------------------------------------
NOTICE_PERIOD_BANDS = [
    # (max_days, score)
    (0,   1.00),   # Immediate
    (15,  1.00),   # Immediate-ish
    (30,  0.95),   # Sub-30
    (45,  0.80),   # Standard
    (60,  0.65),   # Standard
    (90,  0.40),   # Long
    (120, 0.20),   # Very long
]
NOTICE_PERIOD_DEFAULT_SCORE = 0.10  # >120 days

# ---------------------------------------------------------------------------
# Experience Band
# ---------------------------------------------------------------------------
IDEAL_EXPERIENCE_MIN = 5
IDEAL_EXPERIENCE_MAX = 9
PEAK_EXPERIENCE_MIN = 6
PEAK_EXPERIENCE_MAX = 8

# ---------------------------------------------------------------------------
# Education
# ---------------------------------------------------------------------------
RELEVANT_EDUCATION_FIELDS = {
    "computer science", "cs", "cse", "computer engineering",
    "information technology", "it",
    "artificial intelligence", "ai",
    "machine learning", "ml",
    "data science", "data analytics",
    "mathematics", "math", "applied mathematics",
    "statistics", "applied statistics", "biostatistics",
    "electrical engineering", "ece", "eee",
    "electronics", "electronics and communication",
    "computational linguistics", "nlp",
    "operations research",
    "physics", "applied physics",
    "software engineering",
    "information systems",
}

TIER_SCORES = {
    "tier_1": 1.0,
    "tier_2": 0.75,
    "tier_3": 0.50,
    "tier_4": 0.30,
    "unknown": 0.20,
}

RELEVANT_CERTIFICATIONS = {
    "aws certified machine learning",
    "aws machine learning specialty",
    "google cloud professional machine learning engineer",
    "gcp ml engineer",
    "google professional ml engineer",
    "tensorflow developer certificate",
    "deep learning specialization",
    "deeplearning.ai",
    "natural language processing specialization",
    "machine learning engineering for production",
    "mlops specialization",
    "stanford machine learning",
    "coursera machine learning",
    "fast.ai",
    "nvidia deep learning",
    "azure ai engineer",
    "microsoft ai engineer",
    "databricks machine learning",
    "hugging face course",
}

# ---------------------------------------------------------------------------
# Behavioral Scoring Parameters
# ---------------------------------------------------------------------------
RECENCY_DECAY_DAYS = 180       # Half-life for last_active decay
MAX_RESPONSE_TIME_HOURS = 72   # Beyond this, response time score → 0
IDEAL_RESPONSE_TIME_HOURS = 4  # Best possible response time

# ---------------------------------------------------------------------------
# Honeypot Detection Thresholds
# ---------------------------------------------------------------------------
HONEYPOT_MAX_EXPERT_ZERO_DURATION = 3  # Expert skills with 0 duration months
HONEYPOT_MAX_EXPERT_ZERO_ENDORSEMENT = 5  # Expert skills with 0 endorsements
HONEYPOT_CAREER_DURATION_TOLERANCE = 1.5  # 50% excess
HONEYPOT_MAX_SKILL_DURATION_RATIO = 3.0   # Total skill months / career months
HONEYPOT_MIN_ASSESSMENT_FOR_EXPERT = 20   # Expert proficiency needs >= 20 score

# ---------------------------------------------------------------------------
# Keyword Stuffing Detection
# ---------------------------------------------------------------------------
KEYWORD_STUFFING_EXPERT_THRESHOLD = 10  # >10 expert skills with 0 endorsements
KEYWORD_STUFFING_ZERO_DURATION_THRESHOLD = 8  # >8 skills with 0 duration

# ---------------------------------------------------------------------------
# Work Mode Preferences
# ---------------------------------------------------------------------------
WORK_MODE_SCORES = {
    "onsite":    1.0,
    "hybrid":    0.95,
    "flexible":  0.80,
    "remote":    0.65,
    "unknown":   0.50,
}

# ---------------------------------------------------------------------------
# Salary Range (INR LPA) — plausibility bounds
# ---------------------------------------------------------------------------
SALARY_MIN_PLAUSIBLE = 8    # 8 LPA minimum for 5+ yrs experience
SALARY_MAX_PLAUSIBLE = 120  # 120 LPA max plausible for India
SALARY_IDEAL_MIN = 20       # Typical min for this role
SALARY_IDEAL_MAX = 70       # Typical max for this role

# ---------------------------------------------------------------------------
# Career Stability
# ---------------------------------------------------------------------------
MIN_HEALTHY_TENURE_MONTHS = 18  # Less than 18 months = job hopper signal
SHORT_STINT_PENALTY_THRESHOLD = 0.5  # If >50% stints are short, penalize
