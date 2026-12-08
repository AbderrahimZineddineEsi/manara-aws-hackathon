"""AWS Lambda: Invalidate replaced product photos in CloudFront on S3 upload.

Trigger: S3 ObjectCreated:* on bucket dar-al-oud-photos-sam, prefix images/
IAM: AWSLambdaBasicExecutionRole + cloudfront:CreateInvalidation on DISTRIBUTION_ID only.
Design reference: docs/decisions.md §22.
"""
import os
import time
import urllib.parse

import boto3

DISTRIBUTION_ID = os.environ["DISTRIBUTION_ID"]
cf = boto3.client("cloudfront")


def lambda_handler(event, context):
    paths = []
    for record in event.get("Records", []):
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        if key.startswith("images/") and not key.endswith("/"):
            paths.append("/" + key.lstrip("/"))

    if not paths:
        return {"status": "ignored", "paths": []}

    unique_paths = sorted(set(paths))
    resp = cf.create_invalidation(
        DistributionId=DISTRIBUTION_ID,
        InvalidationBatch={
            "Paths": {"Quantity": len(unique_paths), "Items": unique_paths},
            "CallerReference": f"s3-photo-refresh-{int(time.time() * 1000)}",
        },
    )
    inv_id = resp["Invalidation"]["Id"]
    print(f"Created CloudFront invalidation {inv_id} for {unique_paths}")
    return {"status": "invalidated", "invalidation_id": inv_id, "paths": unique_paths}
