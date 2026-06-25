# AI Climate Policy Debate Simulator

A sophisticated multi-agent AI application that simulates a structured debate on climate policy between three geopolitical entities: USA, EU, and China. This project demonstrates advanced AI orchestration patterns including multi-agent systems, Retrieval-Augmented Generation (RAG), and local-first AI deployment.

## Overview

This application showcases:

- **Multi-Agent Systems**: Three independent AI agents, each representing a geopolitical entity with distinct policy positions
- **Retrieval-Augmented Generation (RAG)**: Local vector embeddings and semantic search to ground agent responses in actual policy documents
- **Local-First AI**: Uses Ollama to run large language models locally, ensuring privacy and reducing dependency on cloud APIs
- **FastAPI**: Modern, high-performance REST API with automatic interactive documentation
- **Docker Compose**: One-command deployment of the entire application stack

## Project Structure

```
.
├── .env.example              # Environment variable template
├── docker-compose.yml        # Docker Compose configuration
├── Dockerfile                # API service Docker image
├── requirements.txt          # Python dependencies
├── main.py                   # FastAPI application
├── agents/
│   └── debater.py           # Agent logic for debate participants
├── core/
│   └── rag_service.py       # RAG service for policy retrieval
├── data/
│   └── policies/            # Policy document knowledge base
│       ├── usa_policy.json
│       ├── eu_policy.json
│       └── china_policy.json
├── static/
│   ├── index.html           # Frontend HTML
│   └── script.js            # Frontend JavaScript
├── tests/
│   └── test_debate.py       # Unit and integration tests
└── README.md                # This file
```

## Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development without Docker)
- 4GB+ available disk space (for Ollama models)

## Quick Start

### Using Docker Compose (Recommended)

1. **Clone the repository**
   ```bash
   cd "c:\Users\Mouni\New folder"
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```

3. **Start the application**
   ```bash
   docker-compose up -d
   ```

4. **Wait for services to be healthy**
   ```bash
   docker-compose ps
   ```
   Both `api` and `ollama` should show healthy status.

5. **Access the application**
   - Web UI: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - OpenAPI JSON: http://localhost:8000/openapi.json

6. **Stop the application**
   ```bash
   docker-compose down
   ```

### Local Development (Without Docker)

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env to point to your local Ollama instance
   ```

3. **Start Ollama service** (in a separate terminal)
   ```bash
   ollama serve
   ```

4. **Run the FastAPI application**
   ```bash
   python main.py
   ```

## API Endpoints

### Health Check
- **GET** `/health`
- Returns: `{"status": "ok"}`

### Retrieve Policy Document
- **GET** `/policies/{country_code}`
- Parameters: `country_code` - `usa`, `eu`, or `china`
- Returns: Full policy JSON document

### Start Debate
- **POST** `/debate/start`
- Request body:
  ```json
  {
    "topic": "string (debate topic)",
    "rounds": "integer (1-5)"
  }
  ```
- Returns: Complete debate transcript with all messages

### Example Usage

```bash
# Start a debate
curl -X POST http://localhost:8000/debate/start \
  -H "Content-Type: application/json" \
  -d '{"topic": "Carbon pricing mechanisms", "rounds": 2}'

# Get USA policy
curl http://localhost:8000/policies/usa
```

## Frontend Usage

1. Navigate to http://localhost:8000 in your browser
2. Enter a debate topic (e.g., "Carbon tax implementation strategy")
3. Select the number of rounds (1-5)
4. Click "Start Debate"
5. Watch the debate transcript populate as agents respond
6. Use "Clear All" to reset and start a new debate

## Configuration

### Environment Variables

```bash
OLLAMA_BASE_URL=http://ollama:11434      # Ollama service URL
LLM_MODEL_NAME=llama3:8b                 # Model to use
```

### LLM Models

The application works with any Ollama-compatible model. Some options:

- `llama3:8b` - Recommended for balance of performance and quality
- `llama2:7b` - Lightweight, faster responses
- `mistral:7b` - Good for reasoning tasks
- `neural-chat:7b` - Optimized for conversation

### Downloading Models

After Ollama is running:

```bash
ollama pull llama3:8b
ollama pull mistral:7b
```

## Architecture

### Multi-Agent System

Each agent:
1. Receives the debate topic and history
2. Retrieves relevant policy points via RAG
3. Generates a response using the LLM
4. Extracts stance (supportive/opposed/neutral)
5. Returns formatted message

Agents speak in fixed order: USA → EU → China

### RAG Implementation

1. **Ingestion**: Policy documents are loaded and indexed at startup
2. **Embedding**: Documents are converted to embeddings using `all-MiniLM-L6-v2`
3. **Storage**: Embeddings stored in ChromaDB vector database
4. **Retrieval**: Query embeddings matched against stored vectors to find relevant policy points

### State Management

- Debate state maintained in memory during simulation
- Full transcript returned upon completion
- No persistent storage (session-based)

## Testing

Run the test suite:

```bash
# Run all tests
pytest tests/

# Run with verbose output
pytest tests/ -v

# Run specific test
pytest tests/test_debate.py::TestHealthCheck::test_health_check -v
```

Test coverage includes:
- Health check endpoint
- Policy retrieval
- Debate simulation
- Message structure validation
- Agent ordering
- RAG functionality

## Troubleshooting

### Ollama Connection Failed
- Ensure Ollama service is running: `docker-compose logs ollama`
- Check Ollama is listening on port 11434
- Verify `OLLAMA_BASE_URL` in `.env` matches your setup

### API Fails to Start
- Check Python dependencies: `pip install -r requirements.txt`
- Verify policy files exist in `data/policies/`
- Check port 8000 is available

### Debate Simulation Hangs
- Model inference may take time on first run
- Check LLM model is downloaded: `ollama pull llama3:8b`
- Monitor with: `docker-compose logs api`

### No Response from LLM
- Increase timeout if using slow hardware
- Try a smaller model: `llama2:7b`
- Check Ollama logs for errors

## Performance Considerations

- **First run**: Model download and initialization may take several minutes
- **Debate rounds**: Each round involves 3 LLM calls; expect 30-90 seconds per round depending on hardware
- **Memory**: Reserve 4-8GB for Ollama and API services
- **GPU**: Optional but significantly accelerates inference (10-20x faster)

## Implementation Details

### Prompt Engineering

The system uses structured prompts to ensure coherent, policy-grounded responses:

```
You are the debate representative for [Country].
Topic: [Topic]
Debate history: [Previous messages]
Your country's policies: [Retrieved policy points]
```

Each agent is instructed to:
- Ground responses in official policy
- Engage with previous speakers
- Maintain single-paragraph format
- Declare stance explicitly

### Error Handling

- LLM failures return descriptive error messages
- Missing policy files caught during initialization
- Invalid input validated by Pydantic models
- All endpoints return appropriate HTTP status codes

## Advanced Usage

### Extending with Custom Agents

Add new agents by:
1. Creating new policy JSON files in `data/policies/`
2. Instantiating new agent in `main.py`
3. Adding to `AGENT_ORDER` for debate participation

### Using Different Models

Change `LLM_MODEL_NAME` in `.env`:
```bash
LLM_MODEL_NAME=mistral:7b  # Faster, less capable
LLM_MODEL_NAME=llama3:70b  # Slower, more capable (if you have the resources)
```

### Persisting State

To add persistent storage:
1. Replace in-memory debate state with database calls
2. Use SQLAlchemy with PostgreSQL/SQLite
3. Update endpoints to read/write from database

## Future Enhancements

- Real-time streaming of responses via WebSocket
- Multi-turn user interactions with agents
- Persistent debate history and analytics
- Custom debate moderator agent
- Policy document upload and management
- Debate outcome scoring and analysis

## License

This project is provided for educational purposes.

## Support

For issues, questions, or contributions:
1. Check the Troubleshooting section
2. Review API documentation at `/docs`
3. Check service logs: `docker-compose logs -f`
4. Verify environment configuration

## Credits

Built with:
- FastAPI - https://fastapi.tiangolo.com/
- Ollama - https://ollama.ai/
- ChromaDB - https://www.trychroma.com/
- Sentence Transformers - https://www.sbert.net/
