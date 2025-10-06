# Dockerfile for AWS Lambda Container Image
FROM public.ecr.aws/lambda/python:3.11

# Copy requirements and install dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}
RUN pip3 install -r requirements.txt --no-cache-dir

# Copy function code
COPY lambda_handler.py ${LAMBDA_TASK_ROOT}
COPY main.py ${LAMBDA_TASK_ROOT}
COPY *.py ${LAMBDA_TASK_ROOT}/
COPY *.csv ${LAMBDA_TASK_ROOT}/

# Copy all service directories
COPY api_functions/ ${LAMBDA_TASK_ROOT}/api_functions/
COPY core/ ${LAMBDA_TASK_ROOT}/core/
COPY NO2/ ${LAMBDA_TASK_ROOT}/NO2/
COPY O3/ ${LAMBDA_TASK_ROOT}/O3/
COPY Temperature2m/ ${LAMBDA_TASK_ROOT}/Temperature2m/
COPY Humidity/ ${LAMBDA_TASK_ROOT}/Humidity/
COPY Wind2m/ ${LAMBDA_TASK_ROOT}/Wind2m/
COPY WindDirection/ ${LAMBDA_TASK_ROOT}/WindDirection/
COPY Precipitation/ ${LAMBDA_TASK_ROOT}/Precipitation/
COPY Pressure/ ${LAMBDA_TASK_ROOT}/Pressure/
COPY FIRMS/ ${LAMBDA_TASK_ROOT}/FIRMS/

# Set the CMD to your handler
CMD ["lambda_handler.lambda_handler"]
