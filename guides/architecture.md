# Alex Architecture Overview (S3 Vectors Version)

## System Architecture

The Alex platform uses a modern serverless architecture on AWS, combining AI services with cost-effective infrastructure:

```mermaid
graph TB
    %% API Gateway
    APIGW[fa:fa-shield-alt API Gateway<br/>REST API<br/>API Key Auth]
    
    %% Backend Services
    Lambda[fa:fa-bolt Lambda<br/>alex-ingest<br/>Document Processing]
    Researcher[fa:fa-bolt Lambda<br/>alex-researcher<br/>AI Agent Service]
    
    %% Scheduler Components
    EventBridge[fa:fa-clock EventBridge<br/>Scheduler<br/>Every 2 Hours]
    SchedulerLambda[fa:fa-bolt Lambda<br/>alex-researcher-scheduler<br/>Trigger Research]
    
    %% AI Services
    SageMaker[fa:fa-brain SageMaker<br/>Embedding Model<br/>all-MiniLM-L6-v2]
    Bedrock[fa:fa-robot AWS Bedrock<br/>Nova Pro Model<br/>us-west-2]
    
    %% Data Storage
    S3Vectors[fa:fa-database S3 Vectors<br/>Vector Storage<br/>90% Cost Reduction!]
    ECR[fa:fa-archive ECR<br/>Docker Registry<br/>Researcher Images]
    
    %% Connections
    Researcher -->|Store Research| APIGW
    Researcher -->|Generate| Bedrock
    APIGW -->|Invoke| Lambda
    
    EventBridge -->|Every 2hrs| SchedulerLambda
    SchedulerLambda -->|Call /research| Researcher
    
    Lambda -->|Get Embeddings| SageMaker
    Lambda -->|Store Vectors| S3Vectors
    
    Researcher -.->|Pull Image| ECR
    
    %% Styling
    classDef aws fill:#FF9900,stroke:#232F3E,stroke-width:2px,color:#fff
    classDef ai fill:#10B981,stroke:#047857,stroke-width:2px,color:#fff
    classDef storage fill:#3B82F6,stroke:#1E40AF,stroke-width:2px,color:#fff
    classDef highlight fill:#90EE90,stroke:#228B22,stroke-width:3px,color:#000
    classDef scheduler fill:#9333EA,stroke:#6B21A8,stroke-width:2px,color:#fff
    
    class APIGW,Lambda,Researcher,SageMaker,ECR,SchedulerLambda aws
    class Bedrock ai
    class S3Vectors storage
    class S3Vectors highlight
    class EventBridge scheduler
```

## Component Details

### 1. **S3 Vectors** (NEW! - 90% Cost Reduction)
- **Purpose**: Native vector storage in S3
- **Features**: 
  - Sub-second similarity search
  - Automatic optimization
  - No minimum charges
  - Strongly consistent writes
- **Cost**: ~$30/month (vs ~$300/month for OpenSearch)
- **Scale**: Millions of vectors per index

### 2. **API Gateway**
- **Type**: REST API
- **Auth**: API Key authentication
- **Endpoints**: `/ingest` (POST)
- **Purpose**: Secure access to Lambda functions

### 3. **Lambda Functions**
- **alex-ingest**: Processes documents and stores embeddings
  - Runtime: Python 3.12
  - Memory: 512MB
  - Timeout: 30 seconds
- **alex-researcher-scheduler**: Triggers automated research
  - Runtime: Python 3.12
  - Memory: 256MB
  - Timeout: 180 seconds

### 4. **Researcher Lambda**
- **Function**: alex-researcher (App Runner in the videos)
- **Purpose**: Hosts the AI research agent
- **Package**: Docker container image from ECR
- **Resources**: 2GB RAM, 5 minute timeout
- **Features**: Auto-scaling, public HTTPS Function URL

### 5. **SageMaker Serverless**
- **Model**: sentence-transformers/all-MiniLM-L6-v2
- **Purpose**: Generate 384-dimensional embeddings
- **Memory**: 3GB
- **Concurrency**: 10 max

### 6. **EventBridge Scheduler**
- **Rule**: alex-research-schedule
- **Schedule**: Every 2 hours
- **Target**: alex-researcher-scheduler Lambda
- **Purpose**: Automated research generation

### 7. **AWS Bedrock**
- **Provider**: AWS Bedrock
- **Model**: Amazon Nova Pro (see Step 0 of [Guide 4](4_researcher.md) for other choices)
- **Region**: us-west-2 by default
- **Purpose**: Research generation and analysis
- **Features**: 300K context window, cross-region inference

## Data Flow

1. **Manual Research Flow**:
   ```
   User → Researcher Lambda → Bedrock (generate) → API Gateway → Ingest Lambda → S3 Vectors
   ```

2. **Automated Research Flow**:
   ```
   EventBridge (every 2hrs) → Scheduler Lambda → Researcher Lambda → Bedrock → API Gateway → Ingest Lambda → S3 Vectors
   ```

3. **Direct Ingest Flow**:
   ```
   User → API Gateway → Lambda → SageMaker (embed) → S3 Vectors
   ```

4. **Search Flow** (future):
   ```
   User → API Gateway → Lambda → S3 Vectors (similarity search)
   ```

## Cost Optimization

| Component | Monthly Cost | Notes |
|-----------|-------------|-------|
| S3 Vectors | ~$30 | 90% cheaper than OpenSearch! |
| SageMaker Serverless | ~$5-10 | Pay per request |
| Lambda | ~$1 | Minimal invocations |
| API Gateway | ~$1 | REST API |
| **Total** | **~$37-42** | Previously ~$250+ |

## Security Features

- **API Gateway**: API key authentication
- **IAM Roles**: Least privilege access
- **S3 Vectors**: Always private (no public access)
- **Researcher**: HTTPS by default (the Function URL is public, with no authentication)
- **Secrets**: Environment variables for API keys

## Deployment Architecture

```mermaid
graph LR
    Dev[fa:fa-laptop Developer]
    GH[fa:fa-code-branch GitHub Repo]
    TF[fa:fa-cog Terraform]
    AWS[fa:fa-cloud AWS]
    
    Dev -->|Push| GH
    Dev -->|Run| TF
    TF -->|Deploy| AWS
    
    subgraph AWS Infrastructure
        S3[S3 State]
        Resources[All Resources]
    end
    
    TF -.->|State| S3
    TF -->|Create| Resources
```

## Technology Stack

- **Infrastructure**: Terraform
- **Compute**: Lambda
- **AI/ML**: SageMaker, AWS Bedrock
- **Storage**: S3 Vectors
- **API**: API Gateway
- **Languages**: Python 3.12
- **Container**: Docker

## Key Advantages of S3 Vectors

1. **Cost**: 90% reduction vs traditional vector databases
2. **Simplicity**: Just S3 - no complex infrastructure
3. **Scale**: Handles millions of vectors
4. **Performance**: Sub-second queries
5. **Integration**: Native AWS service

## Future Enhancements

- Frontend application (Next.js)
- User authentication
- Advanced search features
- Real-time updates
- Analytics dashboard