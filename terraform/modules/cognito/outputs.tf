output "user_pool_id" {
  value = aws_cognito_user_pool.hr.id
}

output "user_pool_client_id" {
  value = aws_cognito_user_pool_client.app.id
}

output "client_secret" {
  value     = aws_cognito_user_pool_client.app.client_secret
  sensitive = true
}

output "user_pool_discovery_url" {
  value = "https://cognito-idp.${data.aws_region.current.id}.amazonaws.com/${aws_cognito_user_pool.hr.id}/.well-known/openid-configuration"
}

output "oauth_token_url" {
  value = "https://${aws_cognito_user_pool_domain.hr.domain}.auth.${data.aws_region.current.id}.amazoncognito.com/oauth2/token"
}
