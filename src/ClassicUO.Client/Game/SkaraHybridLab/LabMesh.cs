// SPDX-License-Identifier: BSD-2-Clause

using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.SkaraHybridLab;

internal sealed class LabMesh
{
    public float[][] Vertices;
    public short[] Indices;

    internal static Dictionary<string, LabMesh> Load(string directory) =>
        JsonSerializer.Deserialize<Dictionary<string, LabMesh>>(
            File.ReadAllText(Path.Combine(directory, "meshes.json")), LabLayout.JsonOptions);

    internal VertexPositionNormalTexture[] Build(Vector3 scale)
    {
        var result = new VertexPositionNormalTexture[Vertices.Length];
        for (int i = 0; i < Vertices.Length; i++)
        {
            float[] v = Vertices[i];
            result[i] = new VertexPositionNormalTexture(
                new Vector3(v[0] * scale.X, v[1] * scale.Y, v[2] * scale.Z),
                Vector3.Normalize(new Vector3(v[3] / scale.X, v[4] / scale.Y, v[5] / scale.Z)),
                new Vector2(v[6], v[7]));
        }
        return result;
    }

    internal Vector3[] WalkSurfaceTriangles(VertexPositionNormalTexture[] vertices, Matrix model)
    {
        var result = new List<Vector3>(Indices.Length);
        for (int i = 0; i < Indices.Length; i += 3)
        {
            var a = vertices[Indices[i]];
            var b = vertices[Indices[i + 1]];
            var c = vertices[Indices[i + 2]];
            // The ramp meets the platform. A vertical triangle at that seam can
            // reflect a rolling barrel back up the path even when the tops meet.
            if (a.Normal.Y <= 0)
                continue;
            bool reverse = Vector3.Dot(Vector3.Cross(b.Position - a.Position, c.Position - a.Position), a.Normal) > 0;
            result.Add(Vector3.Transform(a.Position, model));
            result.Add(Vector3.Transform((reverse ? c : b).Position, model));
            result.Add(Vector3.Transform((reverse ? b : c).Position, model));
        }
        return result.ToArray();
    }
}
