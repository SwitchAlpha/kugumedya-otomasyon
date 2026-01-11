# KuguMedya Ticket Bot - Docker Guide

## Building the Docker Image

```bash
docker build -t kugumedya-ticket-bot .
```

## Running the Container

### Option 1: Using environment variables directly
```bash
docker run -d \
  --name ticket-bot \
  -e OPENAI_API_KEY="your-openai-api-key" \
  -e ADMIN_TOKEN="your-admin-token" \
  -e STAFF_NAME="YourStaffName" \
  kugumedya-ticket-bot
```

### Option 2: Using an .env file
Create a `.env` file:
```
OPENAI_API_KEY=your-openai-api-key
ADMIN_TOKEN=your-admin-token
STAFF_NAME=YourStaffName
CHECK_INTERVAL=120
```

Then run:
```bash
docker run -d \
  --name ticket-bot \
  --env-file .env \
  kugumedya-ticket-bot
```

## Managing the Container

### View logs
```bash
docker logs -f ticket-bot
```

### Stop the container
```bash
docker stop ticket-bot
```

### Start the container
```bash
docker start ticket-bot
```

### Remove the container
```bash
docker rm ticket-bot
```

### Restart the container
```bash
docker restart ticket-bot
```

## Notes

- The bot runs continuously and checks for tickets every 120 seconds (configurable via CHECK_INTERVAL)
- Make sure to set your actual API keys and tokens before running
- Use `-d` flag to run in detached mode (background)
- The `-u` flag in CMD ensures unbuffered output for real-time logs
