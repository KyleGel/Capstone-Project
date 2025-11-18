import json
import boto3
import os
from PIL import Image

# S3 client
s3 = boto3.client('s3')

RESIZE_WIDTH = 200 # Define target width

def lambda_handler(event, context):
    try:
        # Input from Step Functions
        source_bucket = event['bucket']
        key = event['key']
        
        # 1. Download the image
        download_path = f'/tmp/{key.split("/")[-1]}'
        s3.download_file(source_bucket, key, download_path)
        
        # 2. Resize the image using Pillow
        with Image.open(download_path) as img:
            original_width, original_height = img.size
            
            # Calculate new height to maintain aspect ratio
            new_height = int((RESIZE_WIDTH / original_width) * original_height)
            resized_img = img.resize((RESIZE_WIDTH, new_height))
            
            # Save the resized image locally
            resized_key = f'resized-{key.split("/")[-1]}'
            upload_path = f'/tmp/{resized_key}'
            resized_img.save(upload_path)
        
        # 3. Upload the resized image to the destination bucket
        s3.upload_file(upload_path, "capstone-resized-images", resized_key)
        
        # Return success status and output path for Step Functions
        return {
            'statusCode': 200,
            'status': 'SUCCESS',
            'resized_key': resized_key,
            'source_key': key
        }
    
    except Exception as e:
        print(f"Error processing image: {e}")
        # Return a non-200 status or a distinct structure for the Choice state to catch
        raise Exception(f"Image Resizing Failed: {str(e)}")
