1.  A user's **HTTP POST request** (containing S3 bucket/key data) hits the **API Gateway**.
2.  API Gateway directly executes the **Step Functions State Machine** (SFN).
3.  SFN calls the **Lambda Function** (`resize_img`).
4.  Lambda fetches the **Original Image (Source S3)**, resizes it using **Pillow** (via a Layer), and saves the **Resized Image (Destination S3)**.
5.  SFN receives the status and completes the job as **Success** or **Failure**.



---

## 🛠️ Deployment Configuration Reference

### 1. 🔑 Environment & Key Identifiers

All resources are deployed in the **`ca-central-1` (Canada Central) region**.

|Identifier Type,  Value,  Notes 
 :---  :---  :--- 
 **AWS Account ID**  `209479270268`, Used in ARNs for the SFN and Lambda. 
 **Lambda ARN**  `arn:aws:lambda:ca-central-1:209479270268:function:resize_img` | The resizing function. 
 **Step Function ARN**  `arn:aws:states:ca-central-1:209479270268:stateMachine:ImageProcessingWorkflow` The workflow orchestrator. 
 **Source Bucket**| `original-images-yourproject-1234`  Where inputs are stored. 
 **Destination Bucket**  `resized-images-yourproject-5678` Lambda's output location. 

### 2. 🛡️ IAM Policies Summary

 Role, Responsibility, Essential Policy Action 
 :---  :---  :--- 
 **`ImageResizeLambdaRole`**  Function Execution  `s3:GetObject`, `s3:PutObject` 
 **`ImageProcessingSFNRole`**  Workflow Orchestration  `lambda:InvokeFunction` 
 **`APIGatewaySFNRole`**  Public Trigger  `states:StartExecution` 

---

## 💻 Code and Service Breakdown

### 3. Lambda Function (`resize_img`) Settings

* **Runtime:** Python 3.x
* **Handler:** `resize_image.lambda_handler`
* **Layer Dependency:** **PillowLayer** (required for `from PIL import Image`)
* **Configuration:** The destination bucket is set via an environment variable.
    * `DESTINATION_BUCKET`: `resized-images-yourproject-5678`

### 4. Step Functions (ASL Definition)

The state machine uses the `Task` type to call the Lambda and the `Choice` state to handle the **`status`** field returned in the Lambda's payload.

```json
{
  "Comment": "Image Processing Workflow",
  "StartAt": "ResizeImageTask",
  "States": {
    "ResizeImageTask": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": {
        "FunctionName": "arn:aws:lambda:ca-central-1:209479270268:function:resize_img",
        "Payload.$": "$"
      },
      "Catch": [
        {"ErrorEquals": ["States.TaskFailed", "Image Resizing Failed"], "Next": "ImageResizingFailed"}
      ],
      "Next": "CheckResizeStatus"
    },
    "CheckResizeStatus": {
      "Type": "Choice",
      "Choices": [
        {"Variable": "$.Payload.status", "StringEquals": "SUCCESS", "Next": "ImageResizingSucceeded"}
      ],
      "Default": "ImageResizingFailed"
    },
    "ImageResizingSucceeded": {"Type": "Succeed"},
    "ImageResizingFailed": {
      "Type": "Fail",
      "Cause": "Image resizing failed, check Lambda logs for details."
    }
  }
}
