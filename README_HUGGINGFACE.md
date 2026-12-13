# Deploying on Hugging Face Spaces

This project is ready for a Hugging Face **Docker Space**.

## 1. Create the Space

1. Create a new Space.
2. Select **Docker** as the SDK.
3. Choose a hardware tier suitable for the application.
4. Add this repository as the Space source.

## 2. Configure secrets

Add this secret in **Settings → Variables and secrets**:

```text
GOOGLE_API_KEY=<your Google AI Studio API key>
```

The key is optional for database-only questions, but required for general Gemini answers.

## 3. Configure variables

Optional variables:

```text
ALLOWED_ORIGINS=https://<your-space-name>.hf.space
WORKERS=1
LOG_LEVEL=info
```

The container automatically listens on port `7860`.

## 4. Persistent data

The included Docker configuration uses `/app/data/digischool.db`. A Hugging Face
Space filesystem is not guaranteed to retain changes across rebuilds. For real
production data, attach a persistent storage volume or migrate the repository
layer to PostgreSQL.

## 5. Verify

After the build completes:

```text
https://<your-space-name>.hf.space/health
https://<your-space-name>.hf.space/
https://<your-space-name>.hf.space/docs
```
