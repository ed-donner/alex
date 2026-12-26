"""
Clean up S3 Vectors database by removing all test data.
This script directly accesses S3 Vectors without going through API Gateway.
"""

import os
import boto3
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from project root
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(env_path, override=True)

# Get configuration
VECTOR_BUCKET = os.getenv('VECTOR_BUCKET')
INDEX_NAME = 'financial-research'
DELETE_BATCH_SIZE = 500  # The most keys S3 Vectors accepts in one delete call

if not VECTOR_BUCKET:
    print("Error: VECTOR_BUCKET not found in .env")
    exit(1)

# Initialize S3 Vectors client
s3_vectors = boto3.client('s3vectors')

def delete_all_vectors():
    """Delete all vectors from the index."""
    print("Cleaning S3 Vectors database...")
    print(f"Bucket: {VECTOR_BUCKET}")
    print(f"Index: {INDEX_NAME}")
    print()

    # List every key in the index, one page at a time
    paginator = s3_vectors.get_paginator('list_vectors')
    pages = paginator.paginate(vectorBucketName=VECTOR_BUCKET, indexName=INDEX_NAME)
    keys = [vector['key'] for page in pages for vector in page['vectors']]

    if not keys:
        print("No vectors found - database is already empty")
        return

    # Delete them in batches, up to the limit for one call
    for start in range(0, len(keys), DELETE_BATCH_SIZE):
        s3_vectors.delete_vectors(
            vectorBucketName=VECTOR_BUCKET,
            indexName=INDEX_NAME,
            keys=keys[start:start + DELETE_BATCH_SIZE]
        )

    print(f"Successfully deleted {len(keys)} vectors")

def main():
    """Clean up the S3 Vectors database."""
    print("=" * 60)
    print("S3 Vectors Database Cleanup")
    print("=" * 60)
    print()
    
    # Confirm before deleting
    response = input("⚠️  This will DELETE ALL vectors. Continue? (yes/no): ")
    if response.lower() != 'yes':
        print("Cleanup cancelled.")
        return
    
    print()
    delete_all_vectors()
    
    print("\n💡 Tip: Run test_ingest_s3vectors.py to add new test data")

if __name__ == "__main__":
    main()