import os
import json
import boto3
import urllib3
import uuid
import time
from datetime import datetime
from zoneinfo import ZoneInfo

# ✅ Environment Variables
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_ENV = os.getenv("PINECONE_ENV")
OPENAI_API_KEY = os.getenv("api_key")
INDEX_NAME = "studybuddy-v2"
PINECONE_HOST = os.getenv("PINECONE_HOST")
SQS_QUEUE_URL = os.getenv("SQS_CLASSIFY_QUEUE_URL")

# ✅ Services
http = urllib3.PoolManager()
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
sqs = boto3.client("sqs")
users_table = dynamodb.Table("Users")
log_table = dynamodb.Table("StudentSession")

# ✅ Embedding Function
def get_embedding(text):
    payload = {
        "input": text,
        "model": "text-embedding-ada-002"
    }
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    url = "https://api.openai.com/v1/embeddings"
    response = http.request("POST", url, body=json.dumps(payload, ensure_ascii=False).encode('utf-8'), headers=headers)
    if response.status != 200:
        raise ValueError(f"Embedding API error: {response.data.decode()}")
    data = json.loads(response.data.decode())
    return data['data'][0]['embedding']

# ✅ Retrieve Context Chunks from Pinecone
def retrieve_context(question, top_k=5):
    question_vector = get_embedding(question)
    body = {
        "vector": question_vector,
        "topK": top_k,
        "includeMetadata": True
    }
    r = http.request("POST",
        f"{PINECONE_HOST}/query",
        body=json.dumps(body, ensure_ascii=False).encode('utf-8'),
        headers={"Api-Key": PINECONE_API_KEY, "Content-Type": "application/json"})
    matches = json.loads(r.data.decode("utf-8")).get("matches", [])
    return [m['metadata']['text'] for m in matches]

# ✅ Main Lambda Handler
def lambda_handler(event, context):
    try:
        print("🔁 Received event:", json.dumps(event, ensure_ascii=False))
        print("🧪 SQS Queue URL =", SQS_QUEUE_URL)

        api_key = os.getenv('api_key')
        if not api_key:
            raise ValueError("API key is not set in environment variables.")

        student_email = event.get('email')
        student_question = event.get('question')

        if not student_email or not student_question:
            return {"statusCode": 400, "body": json.dumps("Missing 'email' or 'question'")}

        # Fetch user profile
        response = users_table.get_item(Key={'Email': student_email})
        student_data = response.get('Item')
        if not student_data:
            return {"statusCode": 404, "body": json.dumps("Student not found.")}

        student_bio = student_data.get('About', 'No About available.')
        student_name = student_data.get('Name', 'No name available.')

        # Retrieve relevant course content
        context_chunks = retrieve_context(student_question)
        context_text = "\n\n".join(context_chunks[:3])

        # Compose prompt to GPT
        gpt_payload = {
            "model": "gpt-4o",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an educational assistant helping students based on course materials."
                        "You must always respond in the language used in the *last user question only*, regardless of context or user bio language."
                        " Format your response using *Markdown*."
                        " Use triple backticks for code examples."
                        " You should use the student's bio to personalize the response."
                        " Try to include examples from the student's interests (e.g., if they like the stock market, use stock-related examples; if they like cars, use car-related examples)."
                        " If the course materials do not fully answer the question, complete your answer using your own general knowledge."
                        " Do not repeat the student's question in the answer."
                    )
                },
                {"role": "user", "content": f"Context:\n{context_text}"},
                {"role": "user", "content": f"Student Info: {student_name}, Bio: {student_bio}"},
                {"role": "user", "content": student_question}
            ]
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }


        url = "https://api.openai.com/v1/chat/completions"
        start_time = time.time()
        response = http.request("POST", url, body=json.dumps(gpt_payload, ensure_ascii=False).encode('utf-8'), headers=headers)
        response_latency = int((time.time() - start_time) * 1000)

        if response.status != 200:
            raise ValueError(f"GPT API call failed: {response.data.decode('utf-8')}")

        model_answer = json.loads(response.data.decode('utf-8'))['choices'][0]['message']['content']

        # Generate UUID for log entry
        log_id = str(uuid.uuid4())
        print(f"🪪 Generated LogID: {log_id}")

        # ✅ Save to DynamoDB first
        log_item = {
            'LogID': log_id,
            'Timestamp': datetime.now(ZoneInfo("Asia/Jerusalem")).isoformat(),
            'StudentName': student_name,
            'StudentEmail': student_email,
            'StudentPrompt': student_question,
            'StudentBio': student_bio,
            'AIAnswer': model_answer,
            'ModelUsed': gpt_payload['model'],
            'ResponseLatency': response_latency,
            'topic': "Pending",
            'subtopic': "Pending"
        }
        log_table.put_item(Item=log_item)
        print("📏 Log saved to DynamoDB")

        # ✅ Now send to SQS
        sqs_payload = {
            "log_id": log_id,
            "email": student_email,
            "question": student_question,
            "answer": model_answer
        }
        print("📤 Sending message to SQS...")
        print("📆 Payload:", json.dumps(sqs_payload, ensure_ascii=False))

        sqs_response = sqs.send_message(
            QueueUrl=SQS_QUEUE_URL,
            MessageBody=json.dumps(sqs_payload, ensure_ascii=False),
            DelaySeconds=60
        )
        print("✅ SQS send_message response:", json.dumps(sqs_response, ensure_ascii=False))

        return {
            "statusCode": 200,
            "body": json.dumps({
                "answer": model_answer,
                "topic": "Pending",
                "subtopic": "Pending"
            }, ensure_ascii=False)
        }

    except Exception as error:
        print("❌ Exception:", str(error))
        return {"statusCode": 500, "body": json.dumps({'error': str(error)})}