# Enterprise AI Content Factory

Production-ready local backend for the Personal Branding AI Content Factory. The system uses Flask, LangGraph, SQLAlchemy, PostgreSQL, local media storage, and a React/Vite UI.

## Current Architecture

- Backend: Flask API, LangGraph content agents, SQLAlchemy models, PostgreSQL DDL scripts.
- Frontend: React/Vite Review Studio in `../ai-content-factory-ui`.
- Source of truth: PostgreSQL for projects, outputs, workflow, brand, media, documents, and analytics metadata.
- Export backup: generated JSON files can still be written to `data/` and downloaded through legacy/content export APIs.
- No external publishing APIs are integrated.

## Setup

```powershell
conda activate agentic_ai_env_2
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`:

```env
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
MOCK_LLM=false
DATABASE_URL=postgresql+psycopg2://content_factory_user:change_me@localhost:5432/personal_branding_os
ENABLE_JSON_EXPORT=true
MEDIA_ROOT=media
BRAND_TEMPLATE_ROOT=brand/templates
```

For local tests without API calls:

```powershell
$env:MOCK_LLM="true"
```

## Database

Create the database:

```powershell
createdb personal_branding_os
```

Apply DDL in order:

```powershell
psql -d personal_branding_os -f db/ddl/002_create_schemas.sql
psql -d personal_branding_os -f db/ddl/003_create_tables.sql
psql -d personal_branding_os -f db/ddl/004_create_views.sql
psql -d personal_branding_os -f db/ddl/005_generation_outputs_sections.sql
psql -d personal_branding_os -f db/ddl/006_section_modification_versioning.sql
psql -d personal_branding_os -f db/ddl/007_visual_asset_generation_workflow.sql
psql -d personal_branding_os -f db/ddl/008_video_ingestion_phase1.sql
psql -d personal_branding_os -f db/ddl/009_document_template_generator.sql
psql -d personal_branding_os -f db/ddl/010_workflow_status_model.sql
```

`001_create_database.sql` can be run by a PostgreSQL admin connection when you want SQL-driven database/user creation. `999_drop_all.sql` is the rollback script.

## Run Backend

```powershell
conda activate agentic_ai_env_2
python app.py
```

Health checks:

```powershell
curl http://127.0.0.1:5000/health
curl http://127.0.0.1:5000/api/v1/health/db
```

## Run Frontend

```powershell
cd ../ai-content-factory-ui
npm install
npm run dev
```

Set the frontend API base if needed:

```env
VITE_API_BASE_URL=http://127.0.0.1:5000
```

Build:

```powershell
npm run build
```

## Tests

Backend:

```powershell
conda activate agentic_ai_env_2
python -m py_compile app.py models/db_models.py services/*.py tests/test_app.py
python -m pytest -q
```

Frontend:

```powershell
cd ../ai-content-factory-ui
npm run build
```

## API Notes

Preferred APIs use `/api/v1`. The legacy `POST /generate-content` route remains for compatibility and internally stores projects/outputs in PostgreSQL.

Core routes:

```text
POST /api/v1/generate-content
POST /api/v1/projects/{project_id}/generate
GET  /api/v1/projects
GET  /api/v1/projects/{project_id}
GET  /api/v1/projects/{project_id}/outputs
GET  /api/v1/projects/{project_id}/outputs/{section_name}
POST /api/v1/projects/{project_id}/modify-section
POST /api/v1/projects/{project_id}/transition
```

Review, media, documents, and brand:

```text
POST /api/v1/projects/{project_id}/feedback
GET  /api/v1/projects/{project_id}/feedback
POST /api/v1/projects/{project_id}/approvals/{gate_name}
GET  /api/v1/projects/{project_id}/visual-assets
POST /api/v1/projects/{project_id}/videos/upload
POST /api/v1/projects/{project_id}/videos/{video_id}/process
POST /api/v1/projects/{project_id}/documents/generate
GET  /api/v1/brand/profile
PUT  /api/v1/brand/profile
POST /api/v1/brand/assets/upload
GET  /api/v1/brand/assets
```

JSON export routes:

```text
GET /api/v1/content
GET /api/v1/content/{topic_id}
```

## Sample Payloads

Sample payloads live in `sample_payloads/`:

- `generate_content.json`
- `modify_section.json`
- `transition.json`
- `generate_document.json`
- `brand_profile.json`

## Curl Examples

Generate content:

```powershell
curl -X POST http://127.0.0.1:5000/api/v1/generate-content `
  -H "Content-Type: application/json" `
  --data-binary "@sample_payloads/generate_content.json"
```

Generate into a known project:

```powershell
curl -X POST http://127.0.0.1:5000/api/v1/projects/11111111-1111-4111-8111-111111111111/generate `
  -H "Content-Type: application/json" `
  --data-binary "@sample_payloads/generate_content.json"
```

List DB outputs:

```powershell
curl http://127.0.0.1:5000/api/v1/projects/11111111-1111-4111-8111-111111111111/outputs
```

Modify one section:

```powershell
curl -X POST http://127.0.0.1:5000/api/v1/projects/11111111-1111-4111-8111-111111111111/modify-section `
  -H "Content-Type: application/json" `
  --data-binary "@sample_payloads/modify_section.json"
```

Transition workflow:

```powershell
curl -X POST http://127.0.0.1:5000/api/v1/projects/11111111-1111-4111-8111-111111111111/transition `
  -H "Content-Type: application/json" `
  --data-binary "@sample_payloads/transition.json"
```

Upload raw video:

```powershell
curl -X POST http://127.0.0.1:5000/api/v1/projects/11111111-1111-4111-8111-111111111111/videos/upload `
  -F "video=@C:/path/to/raw.mp4"
```

Generate document:

```powershell
curl -X POST http://127.0.0.1:5000/api/v1/projects/11111111-1111-4111-8111-111111111111/documents/generate `
  -H "Content-Type: application/json" `
  --data-binary "@sample_payloads/generate_document.json"
```

Update brand profile:

```powershell
curl -X PUT http://127.0.0.1:5000/api/v1/brand/profile `
  -H "Content-Type: application/json" `
  --data-binary "@sample_payloads/brand_profile.json"
```

## Error Responses

API errors return a consistent envelope:

```json
{
  "error": {
    "code": "invalid_uuid",
    "message": "Invalid project_id. Expected UUID.",
    "request_id": "..."
  }
}
```

Requests also include `X-Request-ID` in responses. Backend logs are structured JSON.
