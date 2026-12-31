---
id: job-scheduler
title: Distributed job scheduler
category: projects
date: 2025-11-15
tags: [java, cassandra, redis, distributed-systems]
---
# Distributed job scheduler

I built a job scheduler that runs delayed and recurring jobs across several workers.

## Why Cassandra

I chose Cassandra because the workload is mostly writes and every read looks up jobs by time bucket. I did not need joins, and adding nodes was simpler than sharding a relational database.

## How Redis is used

Redis holds a short lock for each job so that two workers do not run it at the same time.

## What went wrong

My first version put every job for the same hour in one partition, which overloaded a single node. I fixed it by adding a shard number to the partition key.
