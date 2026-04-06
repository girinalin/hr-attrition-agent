data "aws_caller_identity" "current" {}
data "aws_iam_session_context" "current" { arn = data.aws_caller_identity.current.arn }

resource "aws_opensearchserverless_security_policy" "encryption" {
  name = "${var.collection_name}-enc"
  type = "encryption"
  policy = jsonencode({
    Rules       = [{ ResourceType = "collection", Resource = ["collection/${var.collection_name}"] }]
    AWSOwnedKey = true
  })
}

resource "aws_opensearchserverless_security_policy" "network" {
  name = "${var.collection_name}-net"
  type = "network"
  policy = jsonencode([{
    Rules = [
      { ResourceType = "collection", Resource = ["collection/${var.collection_name}"] },
      { ResourceType = "dashboard", Resource = ["collection/${var.collection_name}"] },
    ]
    AllowFromPublic = true
  }])
}

resource "aws_opensearchserverless_access_policy" "data" {
  name = "${var.collection_name}-access"
  type = "data"
  policy = jsonencode([{
    Rules = [
      {
        ResourceType = "index"
        Resource     = ["index/${var.collection_name}/*"]
        Permission   = ["aoss:CreateIndex", "aoss:DeleteIndex", "aoss:UpdateIndex", "aoss:DescribeIndex", "aoss:ReadDocument", "aoss:WriteDocument"]
      },
      {
        ResourceType = "collection"
        Resource     = ["collection/${var.collection_name}"]
        Permission   = ["aoss:DescribeCollectionItems", "aoss:DeleteCollectionItems", "aoss:CreateCollectionItems", "aoss:UpdateCollectionItems"]
      },
    ]
    Principal = concat(
      [data.aws_caller_identity.current.arn, data.aws_iam_session_context.current.issuer_arn],
      var.additional_principals,
    )
  }])
}

resource "awscc_opensearchserverless_collection" "this" {
  name = var.collection_name
  type = "VECTORSEARCH"

  depends_on = [
    aws_opensearchserverless_security_policy.encryption,
    aws_opensearchserverless_security_policy.network,
  ]
}

# Wait for collection to be active before creating the index
resource "time_sleep" "wait_for_collection" {
  create_duration = "60s"
  depends_on      = [aws_opensearchserverless_access_policy.data]
}

resource "opensearch_index" "vector" {
  name               = var.index_name
  number_of_shards   = "2"
  number_of_replicas = "0"
  index_knn          = true

  mappings = jsonencode({
    properties = {
      (var.vector_field)   = { type = "knn_vector", dimension = 1024, method = { name = "hnsw", engine = "faiss" } }
      (var.text_field)     = { type = "text" }
      (var.metadata_field) = { type = "text" }
    }
  })

  force_destroy = true
  depends_on    = [time_sleep.wait_for_collection]

  lifecycle {
    ignore_changes = [number_of_shards, number_of_replicas]
  }
}
