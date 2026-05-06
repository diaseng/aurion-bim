from flask import Flask, jsonify, request
import json
import os

app = Flask(__name__)

# Load engine registry
with open('registry.json') as f:
    engines = json.load(f)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"}), 200

@app.route('/capabilities', methods=['GET'])
def capabilities():
    return jsonify({"engines": engines}), 200

@app.route('/jobs/submit', methods=['POST'])
def submit_job():
    job_data = request.json
    job_id = job_data.get('job_id')
    # Here you would typically enqueue the job for processing
    return jsonify({"job_id": job_id, "status": "submitted"}), 202

@app.route('/jobs/<job_id>', methods=['GET'])
def get_job(job_id):
    # Here you would typically retrieve the job status
    return jsonify({"job_id": job_id, "status": "in progress"}), 200

if __name__ == '__main__':
    app.run(debug=True)