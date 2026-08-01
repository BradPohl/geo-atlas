# Day 1

## Architecture Overview decision
I started with a broad architecture built from the [diagrams as code](https://diagrams.mingrammer.com/) python package.
- I chose this because I wanted a fluid diagraming approach. As AI becomes more relevant, the more I understand the code behind something that can be automated, the better.

I chose to use Lambda over Fargate for querying to mitigate the risk of a runaway system and creating large charges while learning.

I chose AWS to learn it, I have used GCS with work and I want to learn something that I don't use every day.

I currently have dbt for the transformation logic, but am not certain that will be the tool yet. I know DBT, I have not had the opportunity to use it with spatial data yet so I am wondering what will be involved with this.

I want to have this project be configuration-driven. Taskfiles will drive specific parts of the project to allow for someone to easily pick it up and get started.

I will have an API feed the final data into a D3.js frontend to allow users to interact with the data on their own.
- There will also be an export JSON data option for anyone interested in seeing the data that is being represented visually.

Terraform will be implemented to allow for Infrastructure as code.