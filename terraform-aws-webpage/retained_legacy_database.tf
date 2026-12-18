# Preserve the original cluster and writer outside this state on cutover.
# Remove them separately only after a verified backup and explicit approval.
removed {
  from = aws_rds_cluster_instance.personal
  lifecycle {
    destroy = false
  }
}
removed {
  from = aws_rds_cluster.personal
  lifecycle {
    destroy = false
  }
}
