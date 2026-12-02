// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using BepuPhysics;
using BepuPhysics.Collidables;
using BepuPhysics.CollisionDetection;
using BepuPhysics.Constraints;
using BepuPhysics.Trees;
using BepuUtilities;
using BepuUtilities.Memory;
using N = System.Numerics;
using Microsoft.Xna.Framework;
using Matrix = Microsoft.Xna.Framework.Matrix;

namespace ClassicUO.Game.SkaraHybridLab;

internal sealed class LabPhysics : IDisposable
{
    internal const float StepSeconds = 1f / 60;
    private const float Skin = .012f;
    private const float BarrelMass = 6;
    private static readonly Capsule CharacterShape = new(.16f, 1.16f);
    private static readonly N.Vector3 Center = new(0, .74f, 0);

    private readonly BufferPool _pool = new();
    private readonly Simulation _simulation;
    private readonly BodyHandle _character;
    private readonly Dictionary<string, (BodyHandle Handle, Vector3 Size)> _bodies = new(StringComparer.Ordinal);
    private readonly HashSet<int> _nonWalkable = new();
    private readonly HashSet<int> _exhibitSurfaces = new();
    private readonly HashSet<int> _mapSurfaces = new();
    private N.Vector3 _feet;
    internal LabLake Lake { get; set; }
    internal float Seconds { get; private set; }

    internal LabPhysics(Vector3 spawn)
    {
        _feet = To(spawn) + N.Vector3.UnitY * Skin;
        _simulation = Simulation.Create(_pool, new ContactsCallback(), new GravityCallback(), new SolveDescription(8, 2));
        _character = _simulation.Bodies.Add(BodyDescription.CreateKinematic(new RigidPose(_feet + Center),
            new CollidableDescription(_simulation.Shapes.Add(CharacterShape), Skin), new BodyActivityDescription(-1)));
    }

    internal void AddBox(Vector3 center, Vector3 size, bool walkable = true, bool exhibitSurface = false)
    {
        var handle = _simulation.Statics.Add(new StaticDescription(To(center), _simulation.Shapes.Add(new Box(size.X, size.Y, size.Z))));
        if (!walkable)
            _nonWalkable.Add(handle.Value);
        if (exhibitSurface)
            _exhibitSurfaces.Add(handle.Value);
    }

    internal void AddCylinder(Vector3 center, Vector3 size)
    {
        var handle = _simulation.Statics.Add(new StaticDescription(To(center), _simulation.Shapes.Add(new Cylinder(size.X / 2, size.Y))));
        _nonWalkable.Add(handle.Value);
    }

    internal float ExhibitLift(Vector3 feet)
    {
        const float reach = .85f;
        var hit = new SurfaceRay(_exhibitSurfaces) { Distance = reach, MaxHeight = float.PositiveInfinity };
        _simulation.RayCast(To(feet) + N.Vector3.UnitY * reach, -N.Vector3.UnitY, reach, ref hit);
        return reach - hit.Distance;
    }

    internal Vector3? FindExhibitSurface(Vector3 origin, Vector3 direction, float length,
        float maxHeight = float.PositiveInfinity)
    {
        var hit = new SurfaceRay(_exhibitSurfaces) { Distance = length, MaxHeight = maxHeight };
        _simulation.RayCast(To(origin), To(direction), length, ref hit);
        return hit.Distance < length ? origin + direction * hit.Distance : null;
    }

    internal Vector3? FindViewportGround(Vector3 origin, Vector3 direction, float length,
        float maxHeight = float.PositiveInfinity)
    {
        var hit = new SurfaceRay(_exhibitSurfaces, _mapSurfaces) { Distance = length, MaxHeight = maxHeight };
        _simulation.RayCast(To(origin), To(direction), length, ref hit);
        return hit.Distance < length ? origin + direction * hit.Distance : null;
    }

    private struct SurfaceRay(HashSet<int> surfaces, HashSet<int> map = null) : IRayHitHandler
    {
        internal float Distance;
        internal float MaxHeight;

        public bool AllowTest(CollidableReference collidable) => collidable.Mobility == CollidableMobility.Static &&
            (surfaces.Contains(collidable.StaticHandle.Value) || map?.Contains(collidable.StaticHandle.Value) == true);
        public bool AllowTest(CollidableReference collidable, int childIndex) => AllowTest(collidable);
        public void OnRayHit(in RayData ray, ref float maximumT, float t, in N.Vector3 normal,
            CollidableReference collidable, int childIndex)
        {
            if (normal.Y >= .64f && ray.Origin.Y + ray.Direction.Y * t <= MaxHeight + .001f)
                maximumT = Distance = t;
        }
    }

    internal void AddTerrain(ReadOnlySpan<Vector3> vertices, bool exhibitSurface = false, bool mapSurface = false)
    {
        if (vertices.Length == 0)
            return;

        _pool.Take(vertices.Length / 3, out Buffer<Triangle> triangles);
        for (int i = 0; i < triangles.Length; i++)
        {
            int v = i * 3;
            triangles[i] = new Triangle(To(vertices[v]), To(vertices[v + 1]), To(vertices[v + 2]));
        }
        var mesh = new Mesh(triangles, N.Vector3.One, _pool);
        var handle = _simulation.Statics.Add(new StaticDescription(N.Vector3.Zero, _simulation.Shapes.Add(mesh)));
        if (exhibitSurface)
            _exhibitSurfaces.Add(handle.Value);
        if (mapSurface)
            _mapSurfaces.Add(handle.Value);
    }

    internal void AddBarrel(string id, Vector3 position, Vector3 size, float yaw = 0)
    {
        var shape = new Cylinder(size.X / 2, size.Y);
        var rotation = N.Quaternion.CreateFromAxisAngle(N.Vector3.UnitY, yaw) *
            N.Quaternion.CreateFromAxisAngle(N.Vector3.UnitX, MathF.PI / 2);
        var pose = new RigidPose(To(position), rotation);
        var handle = _simulation.Bodies.Add(BodyDescription.CreateDynamic(pose, shape.ComputeInertia(BarrelMass),
            new CollidableDescription(_simulation.Shapes.Add(shape), .035f, ContinuousDetection.Continuous(1e-4f, 1e-4f)),
            new BodyActivityDescription(.025f)));
        _bodies.Add(id, (handle, size));
    }

    internal Matrix Transform(string id)
    {
        ref RigidPose pose = ref _simulation.Bodies.GetBodyReference(_bodies[id].Handle).Pose;
        return Matrix.CreateFromQuaternion(new Quaternion(pose.Orientation.X, pose.Orientation.Y, pose.Orientation.Z, pose.Orientation.W)) *
            Matrix.CreateTranslation(From(pose.Position));
    }

    internal Vector3 Velocity(string id) => From(_simulation.Bodies.GetBodyReference(_bodies[id].Handle).Velocity.Linear);

    internal bool BlocksWorldStep(Vector3 from, Vector3 to)
    {
        var motion = To(to - from);
        var handler = new SweepHit(motion, _nonWalkable);
        var pose = new RigidPose(To(from) + Center + N.Vector3.UnitY * Skin);
        _simulation.Sweep(CharacterShape, pose, new BodyVelocity(motion, N.Vector3.Zero), 1, _pool, ref handler);
        return handler.Found;
    }

    internal void FollowWorldPlayer(Vector3 feet)
    {
        var next = To(feet) + N.Vector3.UnitY * Skin;
        var previous = _feet;
        var displacement = next - previous;
        var horizontal = new N.Vector3(displacement.X, 0, displacement.Z);
        bool continuousStep = horizontal.LengthSquared() <= .18f * .18f && Math.Abs(displacement.Y) < .35f;
        // World steps and visual step height may snap between frames. Keep them
        // out of the impulse calculation and let contact alone push the barrel.
        _feet = next;
        var character = _simulation.Bodies.GetBodyReference(_character);
        character.Pose.Position = (continuousStep ? new N.Vector3(previous.X, next.Y, previous.Z) : next) + Center;
        character.Velocity.Linear = continuousStep ? Limit(horizontal / StepSeconds, 2.4f) : N.Vector3.Zero;
        character.UpdateBounds();
        Seconds += StepSeconds;
        if (Lake != null)
            ApplyBuoyancy();
        _simulation.Timestep(StepSeconds);
        LimitBarrelMotion();
    }

    private void ApplyBuoyancy()
    {
        foreach (var (handle, size) in _bodies.Values)
        {
            var body = _simulation.Bodies.GetBodyReference(handle);
            var pose = body.Pose;
            float radius = size.X * .39f;
            float halfLength = size.Y * .36f;
            if (pose.Position.Y > Lake.Level + radius + halfLength + .06f)
                continue;

            float submersion = 0;
            for (int end = -1; end <= 1; end += 2)
            for (int corner = 0; corner < 4; corner++)
            {
                float x = (corner & 1) == 0 ? -radius : radius;
                float z = (corner & 2) == 0 ? -radius : radius;
                var offset = N.Vector3.Transform(new N.Vector3(x, end * halfLength, z), pose.Orientation);
                var world = pose.Position + offset;
                if (!Lake.TryHeight(world.X, world.Z, Seconds, out float water))
                    continue;

                float wet = Math.Clamp((water - world.Y) / .23f, 0, 1);
                if (wet <= 0)
                    continue;

                body.Awake = true;
                var velocity = body.Velocity;
                var pointVelocity = velocity.Linear + N.Vector3.Cross(velocity.Angular, offset);
                float acceleration = Math.Clamp(24f - pointVelocity.Y * 16f, 0, 55);
                body.ApplyImpulse(N.Vector3.UnitY * (acceleration * wet * BarrelMass * StepSeconds / 8), offset);
                submersion += wet;
            }

            if (submersion > 0)
            {
                // Drag also slows the rolling spin as the barrel enters the lake.
                body.Velocity.Linear *= MathF.Exp(-2.8f * submersion * StepSeconds / 8);
                body.Velocity.Angular *= MathF.Exp(-4.5f * submersion * StepSeconds / 8);
            }
        }
    }

    private void LimitBarrelMotion()
    {
        foreach (var (handle, _) in _bodies.Values)
        {
            var body = _simulation.Bodies.GetBodyReference(handle);
            if (!body.Awake)
                continue;
            ref var velocity = ref body.Velocity;
            var planar = Limit(new N.Vector3(velocity.Linear.X, 0, velocity.Linear.Z), 3.2f);
            velocity.Linear = new N.Vector3(planar.X, Math.Min(velocity.Linear.Y, 1.05f), planar.Z);
            velocity.Angular = Limit(velocity.Angular, 9f);
        }
    }

    private static N.Vector3 Limit(N.Vector3 v, float maximum)
    {
        float lengthSquared = v.LengthSquared();
        return lengthSquared > maximum * maximum ? v * (maximum / MathF.Sqrt(lengthSquared)) : v;
    }

    private struct SweepHit(N.Vector3 motion, HashSet<int> nonWalkable) : ISweepHitHandler
    {
        internal bool Found;
        public bool AllowTest(CollidableReference collidable) => collidable.Mobility == CollidableMobility.Static &&
            nonWalkable.Contains(collidable.StaticHandle.Value);
        public bool AllowTest(CollidableReference collidable, int childIndex) => AllowTest(collidable);
        public void OnHit(ref float maximumT, float t, in N.Vector3 location, in N.Vector3 normal, CollidableReference collidable)
        {
            if (N.Vector3.Dot(normal, motion) >= -.00001f)
                return;
            Found = true;
            maximumT = t;
        }
        public void OnHitAtZeroT(ref float maximumT, CollidableReference collidable)
        {
            // The controller keeps a skin gap. A zero-time hit can result from an
            // adjacent coplanar triangle, which has no normal to slide along.
        }
    }

    private struct ContactsCallback : INarrowPhaseCallbacks
    {
        public void Initialize(Simulation simulation) { }
        public bool AllowContactGeneration(int workerIndex, CollidableReference a, CollidableReference b, ref float margin) =>
            a.Mobility == CollidableMobility.Dynamic || b.Mobility == CollidableMobility.Dynamic;
        public bool AllowContactGeneration(int workerIndex, CollidablePair pair, int childIndexA, int childIndexB) => true;
        public bool ConfigureContactManifold<T>(int workerIndex, CollidablePair pair, ref T manifold, out PairMaterialProperties material)
            where T : unmanaged, IContactManifold<T>
        {
            bool character = pair.A.Mobility == CollidableMobility.Kinematic || pair.B.Mobility == CollidableMobility.Kinematic;
            material = character
                ? new PairMaterialProperties(.26f, .30f, new SpringSettings(18, 1))
                : new PairMaterialProperties(.65f, .55f, new SpringSettings(30, 1));
            return true;
        }
        public bool ConfigureContactManifold(int workerIndex, CollidablePair pair, int childIndexA, int childIndexB, ref ConvexContactManifold manifold) => true;
        public void Dispose() { }
    }

    private struct GravityCallback : IPoseIntegratorCallbacks
    {
        private Vector3Wide _gravity;
        private N.Vector<float> _damping;
        public AngularIntegrationMode AngularIntegrationMode => AngularIntegrationMode.Nonconserving;
        public bool AllowSubstepsForUnconstrainedBodies => false;
        public bool IntegrateVelocityForKinematics => false;
        public void Initialize(Simulation simulation) { }
        public void PrepareForIntegration(float dt)
        {
            Vector3Wide.Broadcast(new N.Vector3(0, -9.8f * dt, 0), out _gravity);
            _damping = new N.Vector<float>(MathF.Pow(.55f, dt));
        }
        public void IntegrateVelocity(N.Vector<int> bodyIndices, Vector3Wide position, QuaternionWide orientation,
            BodyInertiaWide inertia, N.Vector<int> integrationMask, int workerIndex, N.Vector<float> dt, ref BodyVelocityWide velocity)
        {
            velocity.Linear = (velocity.Linear + _gravity) * _damping;
            velocity.Angular *= _damping;
        }
    }

    private static N.Vector3 To(Vector3 value) => new(value.X, value.Y, value.Z);
    private static Vector3 From(N.Vector3 value) => new(value.X, value.Y, value.Z);

    public void Dispose()
    {
        _simulation.Dispose();
        _pool.Clear();
    }
}
