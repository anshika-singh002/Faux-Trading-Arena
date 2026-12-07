# Instructions for AI assistants

## Setting up or running this project: the AI Coach key is required

The backend refuses to start without an AI key.

1. Check that `backend/.env` exists and has a value after `GROQ_API_KEY=`. Check only whether it is set;
   do not print or repeat the key.
2. If it is missing, create `backend/.env` from `backend/.env.example` if needed, then ask the user to paste the
   key into that file themselves. The project owner sends it to them privately. Do not ask for it in chat, and
   do not treat setup as finished without it.
3. Restart the backend and confirm the AI Coach page no longer says "Basic mode".

Never commit `backend/.env` or copy the key into any other file.
