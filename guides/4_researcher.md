# Guide 4: Deploy the Researcher Agent

In this guide, you'll deploy the Alex Researcher service - an AI agent that generates investment research and automatically stores it in your knowledge base.

## Prerequisites

Before starting, ensure you have:
1. Completed Guides 1-3 (SageMaker, S3 Vectors, and Ingest Pipeline deployed)
2. Docker Desktop installed and running
3. AWS CLI configured with your credentials

## REMINDER - MAJOR TIP!!

There's a file `gameplan.md` in the project root that describes the entire Alex project to an AI Agent, so that you can ask questions and get help. There's also an identical `CLAUDE.md` and `AGENTS.md` file. If you need help, simply start your favorite AI Agent, and give it this instruction:

> I am a student on the course AI in Production. We are in the course repo. Read the file `gameplan.md` for a briefing on the project. Read this file completely and read all the linked guides carefully. Do not start any work apart from reading and checking directory structure. When you have completed all reading, let me know if you have questions before we get started.

After answering questions, say exactly which guide you're on and any issues. Be careful to validate every suggestion; always ask for the root cause and evidence of problems. LLMs have a tendency to jump to conclusions, but they often correct themselves when they need to provide evidence.

## What You'll Deploy

<span style="color:red">IMPORTANT: CHANGED SINCE THE VIDEOS:</span> The Researcher now runs on AWS Lambda with a public Function URL, instead of App Runner. This changes some of the steps:
- The default model is now Amazon Nova Pro, and you choose the model in `terraform.tfvars` (Step 0)
- `uv run deploy.py` now does the whole deployment (Step 2)
- Step 3 is now a quick check, because there is no App Runner service to create

The Researcher service is an AWS Lambda function, packaged as a Docker container, that:
- Uses the OpenAI Agents SDK for agent orchestration and tracing
- Uses AWS Bedrock with the Amazon Nova Pro model for AI capabilities
- Employs a Playwright MCP (Model Context Protocol) server for web browsing and data retrieval
- Automatically calls your ingest pipeline to store research in S3 Vectors
- Provides a REST API for generating financial analysis on demand

Here's how it fits into the Alex architecture:

```mermaid
graph LR
    User[User] -->|Research Request| AR[Lambda<br/>Researcher]
    Schedule[EventBridge<br/>Every 2hrs] -->|Trigger| SchedLambda[Lambda<br/>Scheduler]
    SchedLambda -->|Auto Research| AR
    AR -->|Generate Analysis| Bedrock[AWS Bedrock<br/>Nova Pro<br/>us-west-2]
    AR -->|Store Research| API[API Gateway]
    API -->|Process| Lambda[Lambda<br/>Ingest]
    Lambda -->|Embeddings| SM[SageMaker<br/>all-MiniLM-L6-v2]
    Lambda -->|Store| S3V[(S3 Vectors<br/>90% Cheaper!)]
    User -->|Search| S3V
    
    style AR fill:#FF9900
    style Bedrock fill:#FF9900
    style S3V fill:#90EE90
    style Schedule fill:#9333EA
    style SchedLambda fill:#FF9900
```

## Step 0: Choose Your Bedrock Model

### IMPORTANT - CHANGED SINCE THE VIDEOS!!

With many thanks to Student Marcin B. for this crucial extra step.

You no longer need to request access to models in the Bedrock console. If you get rate limit or quota errors, see question 42 in the [FAQ](https://edwarddonner.com/faq/).

The Researcher's Bedrock region and model used to be set in `backend/researcher/server.py`. They are now set in `terraform/4_researcher/terraform.tfvars`, the file you create in Step 1. You don't need to edit `server.py`.

The default is Amazon Nova Pro:

```hcl
bedrock_region = "us-west-2"
researcher_model = "bedrock/us.amazon.nova-pro-v1:0"
```

You can keep these values whichever AWS region you deploy to.

To use a different model, set both values:

| Model | `researcher_model` | `bedrock_region` |
|---|---|---|
| Nova Pro, US | `bedrock/us.amazon.nova-pro-v1:0` | A US region, such as `us-west-2` or `us-east-1` |
| Nova Pro, EU | `bedrock/eu.amazon.nova-pro-v1:0` | An EU region, such as `eu-central-1` |
| Nova Pro, Asia Pacific | `bedrock/apac.amazon.nova-pro-v1:0` | An Asia Pacific region, such as `ap-south-1` |
| OpenAI gpt-oss-120b | `bedrock/converse/openai.gpt-oss-120b-1:0` | `us-west-2` |

If you have already deployed the researcher, run `terraform apply` in `terraform/4_researcher` after changing these values. You don't need to rebuild the Docker image.

Nova Lite can call tools, but a student found it wasn't good enough for this agent. Please use a model from the table. Thank you Yuelin L!

**API keys:**
- No API key is required for Bedrock - AWS IAM handles authentication
- The researcher requires an OpenAI API key for the OpenAI Agents SDK's tracing functionality (to monitor and debug agent execution)

## Step 1: Configure the Infrastructure

First, ensure you have your OpenAI API key and the values from Parts 1 and 3 in your `.env` file.

Open the `.env` file in your project root using Cursor's file explorer and verify you have these values:
- `DEFAULT_AWS_REGION` - From Part 1
- `OPENAI_API_KEY` - Your OpenAI API key (required for agent tracing)
- `ALEX_API_ENDPOINT` - From Part 3
- `ALEX_API_KEY` - From Part 3

If you haven't added your OpenAI API key yet, add this line to the `.env` file:
```
OPENAI_API_KEY=sk-...  # Your actual OpenAI API key (required for agent tracing)
```

Now create your Terraform variables file:

```bash
# Navigate to the terraform/4_researcher directory
# Copy the example variables file
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` and update with your values from the `.env` file:
```hcl
aws_region = "us-east-1"  # Your AWS region (the same as DEFAULT_AWS_REGION in .env)
openai_api_key = "sk-..."  # Your OpenAI API key
alex_api_endpoint = "https://xxxxxxxxxx.execute-api.us-east-1.amazonaws.com/prod/ingest"  # From Part 3
alex_api_key = "your-api-key-here"  # From Part 3
scheduler_enabled = false  # Keep false for now
bedrock_region = "us-west-2"  # Region for Bedrock model calls (see Step 0)
researcher_model = "bedrock/us.amazon.nova-pro-v1:0"  # Amazon Nova Pro (see Step 0)
```

Then initialize Terraform:

```bash
# In the terraform/4_researcher directory (creates local state file)
terraform init
```

## Step 2: Build and Deploy the Researcher

Make sure Docker Desktop is running. This script builds the Docker container and deploys it to Lambda:

```bash
# Navigate to the backend/researcher directory
uv run deploy.py
```

The script will:
1. Create an ECR repository for your Docker images
2. Build a Docker image (with `--platform linux/amd64` for compatibility)
3. Push it to your ECR repository
4. Run `terraform apply` to create the Lambda function, its IAM role and its public Function URL
5. Wait for the Lambda function to be ready
6. Display your service URL

The script approves the Terraform changes for you, so you won't be asked to type `yes`. The first build takes longer, because it installs the Chromium browser.

**Important Note for Apple Silicon Mac Users:**
The deployment script automatically builds for `linux/amd64`, because the Lambda function uses the x86_64 architecture. This is why you'll see "Building Docker image for linux/amd64..." in the output.

When the deployment completes, you'll see:
```
✅ Lambda is active.

🚀 Your service is available at:
   https://xxxxxxxxxx.lambda-url.us-east-1.on.aws/
```

If you change any code in `backend/researcher`, run this script again to redeploy.

## Step 3: Check the Deployment

The script in Step 2 has already created everything. You can see your service URL at any time:

```bash
# Navigate to the terraform/4_researcher directory
terraform output researcher_url
```

## Step 4: Test the Complete System

Now let's test the full pipeline: Research → Ingest → Search.

### 4.1: First, Clean the Database

Clear any existing test data:

```bash
# Navigate to the backend/ingest directory
uv run cleanup_s3vectors.py
```

Type `yes` when prompted. You should see the number of vectors deleted, or a message that the database is already empty.

### 4.2: Generate Research

Now let's generate some investment research:

```bash
# Navigate to the backend/researcher directory
uv run test_research.py
```

This script will:
1. Find your service URL automatically
2. Check that the service is healthy
3. Generate research on a trending topic (default)
4. Display the results
5. Automatically store it in your knowledge base

You can also research specific topics:
```bash
uv run test_research.py "Tesla competitive advantages"
uv run test_research.py "Microsoft cloud revenue growth"
```

The research takes 20-30 seconds as the agent browses financial websites and generates investment insights.

### 4.3: Verify Data Storage

Check that the research was stored:

```bash
# Navigate to the backend/ingest directory
uv run test_search_s3vectors.py
```

You should see your research in the database with:
- The research content
- Embeddings generated by SageMaker
- Metadata including timestamp and topic

### 4.4: Test Semantic Search

Now test that semantic search works:

```bash
uv run test_search_s3vectors.py "electric vehicle market"
```

Even if you search for something different than what was stored, semantic search will find related content.

## Step 5: Test the Researcher

Now that your service is deployed and tested, let's explore its capabilities.

### Test Health Check

Verify the service is healthy. Replace `YOUR_SERVICE_URL` with the address from `terraform output researcher_url`, without the `https://` and the final slash:

**Mac/Linux:**
```bash
curl https://YOUR_SERVICE_URL/health
```

**Windows PowerShell:**
```powershell
Invoke-WebRequest -Uri "https://YOUR_SERVICE_URL/health" | ConvertFrom-Json
```

The response includes the model in use:
```json
{
  "service": "Alex Researcher",
  "status": "healthy",
  "alex_api_configured": true,
  "bedrock_model": "bedrock/us.amazon.nova-pro-v1:0"
}
```

### Try Different Topics

1. **Generate Multiple Analyses:**
   ```bash
   uv run test_research.py "NVIDIA AI chip market share"
   uv run test_research.py "Apple services revenue growth"
   uv run test_research.py "Gold vs Bitcoin as inflation hedge"
   ```

2. **Search Across Topics:**
   ```bash
   # Navigate to the backend/ingest directory
   uv run test_search_s3vectors.py "artificial intelligence"
   uv run test_search_s3vectors.py "inflation protection"
   ```

3. **Build Your Knowledge Base:**
   Try different investment topics and build a comprehensive knowledge base for portfolio management.

## Step 6: Enable Automated Research (Optional)

Now let's enable automated research that runs every 2 hours to continuously gather the latest financial insights and build your knowledge base.

### Enable the Scheduler

The scheduler is disabled by default. To enable it:

```bash
# Navigate to the terraform/4_researcher directory if not already there
# Edit your terraform.tfvars file
```

Change the `scheduler_enabled` value in `terraform.tfvars`:
```hcl
scheduler_enabled = true  # Changed from false
```

Then apply the change:
```bash
terraform apply
```

**Windows PowerShell:**
```powershell
# Navigate to the terraform/4_researcher directory
# Edit terraform.tfvars to set scheduler_enabled = true
# Then apply the change
terraform apply
```

Type `yes` when prompted. You'll see:
- New resources being created (Lambda function and EventBridge schedule)
- Output showing `scheduler_status = "Enabled - Running every 2 hours"`

**Note:** The scheduler uses a second, small Lambda function to call your Researcher's URL. This is necessary because the research can take 30-60 seconds, but EventBridge API Destinations have a 5-second timeout limit.

### Verify Scheduler Status

Check the current scheduler status:

```bash
terraform output scheduler_status
```

### Monitor Automated Research

The scheduler will call your `/research` endpoint every 2 hours. You can:

1. Check the scheduler's logs to see when it runs:
```bash
aws logs tail /aws/lambda/alex-researcher-scheduler --follow
```
If a run fails, the error is in these logs. It also counts as an error on the function's **Monitor** tab in the Lambda console.

2. Check the Researcher's logs to see the actual research being performed:
```bash
aws logs tail /aws/lambda/alex-researcher --follow
```

3. Search your S3 Vectors database to see the accumulated research:
```bash
# Navigate to the backend/ingest directory
uv run test_search_s3vectors.py
```

### Disable the Scheduler (When Needed)

When you want to stop the automated research (to save on API costs):

**Mac/Linux:**
```bash
# Navigate to the terraform/4_researcher directory
terraform apply -var="scheduler_enabled=false"
```

**Windows PowerShell:**
```powershell
# Navigate to the terraform/4_researcher directory
terraform apply -var="scheduler_enabled=false"
```

This will remove the scheduler but keep all your other services running.

## Troubleshooting

### The deployment fails
- Ensure Docker is running
- Verify your AWS credentials are configured
- Ensure you have run `terraform init` in `terraform/4_researcher`
- Check that your ECR repository exists: `aws ecr describe-repositories`

### "Health check failed" with "Read timed out"
- The first request after a deployment or a quiet period has to start the Lambda function, which can take longer than the test script's 10 second limit
- Run `uv run test_research.py` again

### The service won't start
- Check the logs: `aws logs tail /aws/lambda/alex-researcher --since 10m`
- Check that the function is active: `aws lambda get-function --function-name alex-researcher --query Configuration.State`
- The Docker image must be built for `linux/amd64`. Run `uv run deploy.py` to rebuild and redeploy

### The research request times out
- The agent may be browsing several web pages. The test script and the Lambda function both stop after 5 minutes
- Check the logs to see how far it got: `aws logs tail /aws/lambda/alex-researcher --since 10m`

### "bedrock does not support parameters: ['tools']"
- The model in `researcher_model` isn't recognized as one that can call tools, which the Researcher needs
- Use a model from the table in Step 0, then run `terraform apply` in `terraform/4_researcher`

### "Invalid model identifier" or other Bedrock errors
- Check that `researcher_model` and `bedrock_region` in `terraform.tfvars` match a row of the table in Step 0
- Check that your IAM role has Bedrock permissions (should be added by Terraform)
- For rate limit or quota errors, see question 42 in the [FAQ](https://edwarddonner.com/faq/)

## Clean Up (Optional)

If you want to stop ALL services to avoid charges:

```bash
# Navigate to the terraform/4_researcher directory
terraform destroy
```

This will remove all AWS resources created in this guide.

## Summary

You've successfully deployed an agentic AI system that can research, analyze, and manage investment knowledge. The system uses modern cloud-native architecture with automatic scaling, vector search, and AI agents working together to provide intelligent financial insights.

## Save Your Configuration

Before moving to the next guide, ensure your `.env` file is up to date:

```bash
# Navigate to the project root and edit .env
# Use your preferred text editor (nano, vim, or open in Cursor)
```

Verify you have all values from Parts 1-4:
```
# Part 1
AWS_ACCOUNT_ID=123456789012
DEFAULT_AWS_REGION=us-east-1

# Part 2
SAGEMAKER_ENDPOINT=alex-embedding-endpoint

# Part 3
VECTOR_BUCKET=alex-vectors-123456789012
ALEX_API_ENDPOINT=https://xxxxxxxxxx.execute-api.us-east-1.amazonaws.com/prod/ingest
ALEX_API_KEY=your-api-key-here

# Part 4
OPENAI_API_KEY=sk-...
```

## What's Next?

Congratulations! You now have a complete AI research pipeline:
1. **Researcher Agent** (Lambda) - Generates investment analysis using Amazon Nova Pro on Bedrock
2. **Ingest Pipeline** (Lambda) - Processes and stores documents
3. **Vector Database** (S3 Vectors) - Cost-effective semantic search
4. **Embedding Model** (SageMaker) - Creates semantic representations
5. **Automated Scheduler** (EventBridge + Lambda) - Optional, runs research every 2 hours

Your system can now:
- Generate professional investment research on demand
- Automatically store and index all research
- Perform semantic search across your knowledge base
- Scale automatically with demand
- Continuously build knowledge with scheduled research

Continue to: [5_database.md](5_database.md) where we'll set up Aurora Serverless v2 PostgreSQL to manage user portfolios and financial data!