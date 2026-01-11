# Use Python 3.11 slim image for smaller size
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY auto.py .

# Set environment variables (these should be overridden at runtime)
ENV OPENAI_API_KEY=""
ENV ADMIN_TOKEN=""
ENV STAFF_NAME="SwitchAlpha"
ENV CHECK_INTERVAL=120

# Run the bot
CMD ["python", "-u", "auto.py"]
