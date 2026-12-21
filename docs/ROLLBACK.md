# Release rollback

Record the current release SHA, Alembic revision, backup digest and maintenance window. Complete the [backup and restore drill](OPERATIONS.md) before any incompatible migration.

1. Check public readiness, VM1 origin readiness, API/container logs and VM2 connectivity. Pause new writes for a schema-related incident.
2. If the prior image supports the current revision, activate it using the deployment lock. Confirm both endpoints before reopening writes.

   ```sh
   flock -w 120 /opt/smartbooking/deploy.lock \
     /opt/smartbooking/bin/activate-release.sh "$PREVIOUS_RELEASE_SHA" --rollback
   ```

3. The v1.1 image expects `0002`, while v1.2 expects `0003`. Prefer an approved forward fix if recoverable. If restore is required, preserve the failed database, restore the pre-release snapshot into a fresh database, verify representative row counts and reconcile intervening writes before switching. Activate the image that matches the restored revision.
4. Reapply runtime grants where needed. Verify reservation exclusion, private tracking, login, queue and finance. Repeat the HTTPS and monitoring checks and record the affected period.

The downgrade drops images and changes queue state semantics. Use the approved restore path for a live reversal.
