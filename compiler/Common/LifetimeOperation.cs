namespace Lyric;

// Value-like vocabulary for the checker-local lifetime graph. These operations
// describe analysis effects, not runtime instructions or persistent model owners.
internal enum LifetimeOperation
{
    // Control-flow node with no state change.
    Join = 0,

    // Acquire a storage-path handle.
    AcquireStorage = 1,

    // Check that a storage-path handle remains valid.
    UseStorage = 2,

    // Invalidate affected storage paths after mutation.
    MutateStorage = 3,

    // Check an ordered obligation imported from a call.
    CallObligation = 4,

    // Acquire the identities represented by an object value.
    AcquireObject = 5,

    // Check that an object value remains valid.
    UseObject = 6,

    // Apply possible destruction of a class instance.
    DestroyClass = 7,

    // Mark a cleanup holder as possibly occupied.
    OccupyHolder = 8,

    // Release a holder and clear its occupancy.
    ReleaseHolder = 9,

    // Clear holder occupancy without releasing transferred contents.
    MoveHolder = 10,

    // Apply possible partial release without clearing possible occupancy.
    PartiallyReleaseHolder = 11,

    // End local storage independently of ownership cleanup.
    EndLocalStorage = 12,

    // Snapshot target identities and invalidations, optionally at greater array depth.
    CopyTargets = 13,

    // Record successful function exit after applicable cleanup.
    FunctionExit = 14,

    // Replace a caller slot with saved callee exit alternatives.
    StoreContainedReference = 15,

    // Attach ordered live slot identities of the selected referent.
    AttachContainedReference = 16,

    // Snapshot a contained-reference slot into an occurrence handle.
    LoadContainedReference = 17,

    // Narrow live referent slots to an inline component.
    SelectComponentSlots = 18,

    // Store a saved value occurrence through selected live storage.
    StoreThroughSlots = 19,

    // Map a finite formal storage graph to caller values and destinations.
    MapFormalStorage = 20,

    // Import contained-reference slots established by an initializer.
    ImportInitializerSlots = 21,

    // Reject a use when any incoming path consumed the local owner.
    RequireAvailableSource = 22,

    // Mark a local owner consumed by an owning boundary.
    ConsumeSource = 23,

    // Make a fully reinitialized local owner available again.
    ResetSource = 24,
}
