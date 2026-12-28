# Gemini through its OpenAI endpoint. include_thoughts only makes the summary of the thinking readable. The thinking itself stays at the default.
# The key: set KEYCMD to a command that prints it. run.sh gives it to agent.py on stdin.
export KEYCMD=${KEYCMD:-} LIMIT=1500 EXTRA_HEADERS='{}' EXTRA_BODY='{"extra_body":{"google":{"thinking_config":{"include_thoughts":true}}}}'
GEMINI=openai:https://generativelanguage.googleapis.com/v1beta/openai
