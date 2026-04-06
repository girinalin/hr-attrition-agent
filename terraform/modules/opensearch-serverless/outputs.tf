output "collection_arn" { value = awscc_opensearchserverless_collection.this.arn }
output "collection_name" { value = awscc_opensearchserverless_collection.this.name }
output "index_name" { value = opensearch_index.vector.name }
