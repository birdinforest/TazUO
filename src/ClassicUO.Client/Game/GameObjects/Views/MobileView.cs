// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.Data;
using ClassicUO.Game.Scenes;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Renderer;
using ClassicUO.Utility;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using System;
using System.Collections.Generic;

namespace ClassicUO.Game.GameObjects
{
    public partial class Mobile
    {
        private const int SIT_OFFSET_Y = 4;
        private EquipConvData? _equipConvData;
        private int _characterFrameStartY;
        private int _startCharacterWaistY;
        private int _startCharacterKneesY;
        private TextBox _nameText;
        private Point _dragonRiderDrawOffset;
        private bool _dragonRiderModelDrawn;

        // Extra vertical space to reserve above the overhead name/title so speech and
        // damage text drawn by other systems (Mobile.UpdateTextCoordsV, OverheadDamage)
        // doesn't overlap it.
        internal int NameOverheadTextExtraHeight =>
            ProfileManager.CurrentProfile != null && ProfileManager.CurrentProfile.ShowMobileNameOverhead && _nameText != null
                ? _nameText.Height + 5
                : 0;

        public override bool Draw(UltimaBatcher2D batcher, int posX, int posY, float depth)
        {
            if (IsDestroyed || !AllowedToDraw || !IsVisible)
            {
                return false;
            }

            // Check if player character should be hidden via Hide HUD system
            if (this is PlayerMobile player && !player.IsVisible)
            {
                return false;
            }

            Profile profile = _profile ?? Profile.DefaultPreviewProfile;
            Managers.AuraManager auraManager = World.AuraManager;
            int clientViewRange = World.ClientViewRange;

            bool charSitting = false;
            ushort overridenHue = 0;

            AnimationsLoader.SittingInfoData seatData = AnimationsLoader.SittingInfoData.Empty;
            _equipConvData = null;
            FrameInfo.X = 0;
            FrameInfo.Y = 0;
            FrameInfo.Width = 0;
            FrameInfo.Height = 0;

            posY -= 3 + (IsPlayer ? Scenes.GameScene.Instance?.SkaraExhibitVisualLift ?? 0 : 0);
            int drawX = posX + (int)Offset.X + 22;
            int drawY = posY + (int)(Offset.Y - Offset.Z) + 22;

            var scene = GameScene.Instance;
            var flightDelta = scene?.DragonFlightScreenDelta(this) ?? Vector2.Zero;
            drawX += (int)MathF.Round(flightDelta.X);
            drawY += (int)MathF.Round(flightDelta.Y);
            _dragonRiderDrawOffset = new Point((int)MathF.Round(flightDelta.X), (int)MathF.Round(flightDelta.Y));
            _dragonRiderModelDrawn = false;
            Vector3 saddle = default;
            bool dragonModel = scene?.TryDrawWorldDragon(batcher, this, new Vector2(drawX, drawY + 3), out saddle) == true;
            if (dragonModel && Mount == null)
                return true;

            // Cache boolean values
            bool isDead = IsDead;
            bool isHidden = IsHidden;
            bool isPlayer = IsPlayer;
            bool hasShadow = !dragonModel && !isDead && !isHidden && profile.ShadowsEnabled &&
                Scenes.GameScene.Instance?.SkaraCameraRotated != true;
            bool inParty = InParty;
            bool isHuman = IsHuman;
            bool isGargoyle = IsGargoyle;
            bool isSelected = ReferenceEquals(SelectedObject.Object, this);

            if (auraManager.IsEnabled)
            {
                auraManager.Draw(
                    batcher,
                    drawX,
                    drawY,
                    profile.PartyAura && inParty
                        ? profile.PartyAuraHue
                        : Notoriety.GetHue(NotorietyFlag),
                    depth + 1f
                );
            }

            float finalAlpha = isPlayer && profile.PlayerConstantAlpha != 100 ? profile.PlayerConstantAlpha / 100f : AlphaHue / 255f;
            Vector3 hueVec = ShaderHueTranslator.GetHueVector(0, false, finalAlpha);

            // Simplified hue override logic
            if (isSelected && profile.HighlightGameObjects)
            {
                overridenHue = Constants.HIGHLIGHT_CURRENT_OBJECT_HUE;
                hueVec.Y = 1;
            }
            else if (SelectedObject.HealthbarObject == this)
            {
                overridenHue = Notoriety.GetHue(NotorietyFlag);
            }
            else if (profile.NoColorObjectsOutOfRange && Distance > clientViewRange)
            {
                overridenHue = Constants.OUT_RANGE_COLOR;
                hueVec.Y = 1;
            }
            else if (World.Player != null && World.Player.IsDead && profile.EnableBlackWhiteEffect)
            {
                overridenHue = Constants.DEAD_RANGE_COLOR;
                hueVec.Y = 1;
            }
            else if (isHidden)
            {
                overridenHue = profile.HiddenBodyHue;
                hueVec = ShaderHueTranslator.GetHueVector(0, false, (float)profile.HiddenBodyAlpha / 100);
            }
            else
            {
                overridenHue = 0;

                if (isDead && !isHuman)
                {
                    overridenHue = 0x0386;
                }
                else if (!isDead)
                {
                    // Use single if-else chain instead of nested conditions
                    if (profile.HighlightMobilesByInvul && NotorietyFlag != NotorietyFlag.Invulnerable && IsYellowHits)
                    {
                        overridenHue = profile.InvulnerableHue;
                    }
                    else if (profile.HighlightMobilesByParalize && IsParalyzed && NotorietyFlag != NotorietyFlag.Invulnerable)
                    {
                        overridenHue = profile.ParalyzedHue;
                    }
                    else if (profile.HighlightMobilesByPoisoned && IsPoisoned)
                    {
                        overridenHue = profile.PoisonHue;
                    }
                }
            }

            if (!isPlayer)
            {
                Managers.TargetManager targetManager = World.TargetManager;
                if ((targetManager.IsTargeting && isSelected) || (Serial == targetManager.LastAttack && !profile.DisableGrayEnemies))
                    overridenHue = Notoriety.GetHue(NotorietyFlag);
                else if (inParty && profile.OverridePartyAndGuildHue)
                    overridenHue = profile.FriendHue;
            }

            ProcessSteps(out byte dir);
            byte worldFacing = (byte)(dir & 7);
            if (Scenes.GameScene.Instance?.SkaraCameraDirectionOffset is int angleOffset && angleOffset != 0)
                dir = (byte)((dir + angleOffset) & 7);
            byte layerDir = dir;

            Client.Game.UO.Animations.GetAnimDirection(ref dir, ref IsFlipped);

            ushort graphic = GetGraphicForAnimation();
            byte animGroup = GetGroupForAnimation(this, graphic, true);
            byte animIndex = AnimIndex;
            if (isPlayer && Scenes.GameScene.Instance?.TryGetSkaraSwingAnimation(this, graphic, dir,
                    out byte previewGroup, out byte previewFrame) == true)
            {
                animGroup = previewGroup;
                animIndex = previewFrame;
            }

            Item mount = Mount;
            if (mount != null)
            {
                // Validate mount still exists - don't modify state during rendering
                if (World.Items.Get(mount.Serial) == null)
                {
                    mount = null;
                }
            }

            sbyte mountOffsetY = 0;
            bool castUnmountedShadow = false;

            if (dragonModel)
            {
                // Rebase the native mounted animation from its sprite origin to the rider's pelvis.
                byte sourceFrame = animIndex;
                if (GetTexture(graphic, animGroup, ref sourceFrame, dir, out var riderFrame, out _) &&
                    riderFrame.Texture != null)
                {
                    const float mountedPelvisFromTop = .45f;
                    saddle.Y += (riderFrame.UV.Height * (1f - mountedPelvisFromTop) + riderFrame.Center.Y) * Scale;
                }

                var seat = new Point((int)MathF.Round(saddle.X), (int)MathF.Round(saddle.Y));
                drawX += seat.X;
                drawY += seat.Y;
                _dragonRiderDrawOffset += seat;
                // DrawInternal adds one depth unit to the first slice of the native rider.
                depth = saddle.Z - 1f + .04f;
                _dragonRiderModelDrawn = true;
            }
            else if (isHuman && !isDead && mount != null && mount.Graphic != 0x3E96)
            {
                ushort mountGraphic = scene?.HasFlyingDragonMount(this) == true
                    ? HdAnimationFrames.MountedDragon : mount.GetGraphicForAnimation();
                byte animGroupMount = 0;

                if (
                    mountGraphic != 0xFFFF
                    && mountGraphic < Client.Game.UO.Animations.MaxAnimationCount
                )
                {
                    bool drawMountAsSingleLayer = false;
                    if (Mounts.TryGet(mount.Graphic, out MountInfo mountInfo))
                    {
                        mountOffsetY = mountInfo.OffsetY;
                        drawMountAsSingleLayer = mountInfo.DrawAsSingleLayer;
                    }

                    // Calculate animation group once
                    animGroupMount = GetGroupForAnimation(this, mountGraphic);

                    if (hasShadow)
                    {
                        bool previewShadow = GameScene.Instance?.LightingPreview.OverrideTime == true;
                        DrawInternal(
                            batcher,
                            this,
                            null,
                            drawX,
                            drawY + (previewShadow ? mountOffsetY : 10),
                            hueVec,
                            IsFlipped,
                            animIndex,
                            true,
                            graphic,
                            animGroup,
                            dir,
                            isHuman,
                            false,
                            false,
                            false,
                            depth,
                            mountOffsetY,
                            overridenHue,
                            charSitting,
                            shadowAnchorY: drawY
                        );

                        DrawInternal(
                            batcher,
                            this,
                            mount,
                            drawX,
                            drawY,
                            hueVec,
                            IsFlipped,
                            animIndex,
                            true,
                            mountGraphic,
                            animGroupMount,
                            dir,
                            isHuman,
                            false,
                            false,
                            false,
                            depth,
                            mountOffsetY,
                            overridenHue,
                            charSitting,
                            shadowAnchorY: drawY
                        );
                    }

                    DrawInternal(
                        batcher,
                        this,
                        mount,
                        drawX,
                        drawY,
                        hueVec,
                        IsFlipped,
                        animIndex,
                        false,
                        mountGraphic,
                        animGroupMount,
                        dir,
                        isHuman,
                        false,
                        true,
                        false,
                        depth,
                        mountOffsetY,
                        overridenHue,
                        charSitting,
                        drawAsSingleLayer: drawMountAsSingleLayer
                    );

                    drawY += mountOffsetY;
                }
            }
            else
            {
                if (TryGetSittingInfo(out seatData))
                {
                    animGroup = (byte)PeopleAnimationGroup.Stand;
                    animIndex = 0;

                    ProcessSteps(out dir);

                    Client.Game.UO.FileManager.Animations.FixSittingDirection(
                        ref dir,
                        ref IsFlipped,
                        ref drawX,
                        ref drawY,
                        ref seatData
                    );

                    drawY += SIT_OFFSET_Y;

                    if (dir == 3)
                    {
                        if (isGargoyle)
                        {
                            drawY -= 30 - SIT_OFFSET_Y;
                            animGroup = 42;
                        }
                        else
                        {
                            animGroup = 25;
                        }
                    }
                    else if (isGargoyle)
                    {
                        animGroup = 42;
                    }
                    else
                    {
                        charSitting = true;
                    }
                }
                else
                    castUnmountedShadow = hasShadow;
            }

            if (isPlayer && PlayerAnimationCapture.IsActive)
                PlayerAnimationCapture.Record(this, drawX, drawY, graphic, animGroup, animIndex,
                    layerDir, dir, IsFlipped, mount != null, charSitting);

            if (isPlayer && finalAlpha == 1f && !charSitting)
                GameScene.Instance?.CaptureSkaraOrbitShadow(this, worldFacing, animGroup, animIndex);

            if (castUnmountedShadow && GameScene.Instance?.HasSkaraPlayerShadow(this) != true)
            {
                DrawInternal(
                    batcher,
                    this,
                    null,
                    drawX,
                    drawY,
                    hueVec,
                    IsFlipped,
                    animIndex,
                    true,
                    graphic,
                    animGroup,
                    dir,
                    isHuman,
                    false,
                    false,
                    false,
                    depth,
                    mountOffsetY,
                    overridenHue,
                    charSitting
                );
            }
            DrawInternal(
                batcher,
                this,
                null,
                drawX,
                drawY,
                hueVec,
                IsFlipped,
                animIndex,
                false,
                graphic,
                animGroup,
                dir,
                isHuman,
                false,
                false,
                isGargoyle,
                depth,
                mountOffsetY,
                overridenHue,
                charSitting,
                outlineColor: OutlineColor
            );

            if (!IsEmpty)
            {
                for (int i = 0; i < Constants.USED_LAYER_COUNT; i++)
                {
                    Layer layer = LayerOrder.UsedLayers[layerDir, i];

                    Item item = FindItemByLayer(layer);

                    if (item == null)
                    {
                        continue;
                    }

                    if (IsDead && (layer == Layer.Hair || layer == Layer.Beard))
                    {
                        continue;
                    }

                    if (isHuman)
                    {
                        bool hideLayersForSelf = profile.HideLayersForSelf;

                        if (profile.HiddenLayersEnabled && profile.HiddenLayers.Contains((int)layer) && ((hideLayersForSelf && IsPlayer) || !hideLayersForSelf))
                        {
                            continue;
                        }

                        if (IsCovered(this, layer))
                        {
                            continue;
                        }

                        if (item.ItemData.AnimID != 0)
                        {
                            graphic = item.ItemData.AnimID;

                            if (isGargoyle)
                            {
                                FixGargoyleEquipments(ref graphic);
                            }

                            if (
                                Client.Game.UO.FileManager.Animations.EquipConversions.TryGetValue(
                                    Graphic,
                                    out Dictionary<ushort, EquipConvData> map
                                )
                            )
                            {
                                if (map.TryGetValue(item.ItemData.AnimID, out EquipConvData data))
                                {
                                    _equipConvData = data;
                                    graphic = data.Graphic;
                                }
                            }

                            byte group = isGargoyle /*&& item.ItemData.IsWeapon*/
                                        && seatData.Graphic == 0
                                ? GetGroupForAnimation(this, graphic, true)
                                : animGroup;

                            DrawInternal(
                                batcher,
                                this,
                                item,
                                drawX,
                                drawY,
                                hueVec,
                                IsFlipped,
                                animIndex,
                                false,
                                graphic,
                                group,
                                dir,
                                isHuman,
                                true,
                                false,
                                isGargoyle,
                                depth,
                                mountOffsetY,
                                overridenHue,
                                charSitting,
                                outlineColor: OutlineColor
                            );

                            if (layer == Layer.Robe && Settings.GlobalSettings.CustomServer == Settings.CustomServers.Eventine)
                            {
                                // Search for item with graphic 0xA413
                                Item aboveRobe = GetItemByGraphic(0xA413);

                                if (aboveRobe != null)
                                {
                                    ushort specialGraphic = aboveRobe.ItemData.AnimID != 0 ? aboveRobe.ItemData.AnimID : aboveRobe.Graphic;
                                    if (isGargoyle)
                                        FixGargoyleEquipments(ref specialGraphic);
                                    byte specialGroup = isGargoyle ? GetGroupForAnimation(this, specialGraphic, true) : animGroup;
                                    DrawInternal(
                                        batcher,
                                        this,
                                        aboveRobe,
                                        drawX,
                                        drawY,
                                        hueVec,
                                        IsFlipped,
                                        animIndex,
                                        false,
                                        specialGraphic,
                                        specialGroup,
                                        dir,
                                        isHuman,
                                        true,
                                        false,
                                        isGargoyle,
                                        depth,
                                        mountOffsetY,
                                        overridenHue,
                                        charSitting,
                                        outlineColor: OutlineColor
                                    );
                                }
                            }
                        }
                        else
                        {
                            if (item.ItemData.IsLight)
                            {
                                GameScene.Instance?.AddLight(this, item, drawX, drawY);
                            }
                        }

                        _equipConvData = null;
                    }
                    else
                    {
                        if (item.ItemData.IsLight)
                        {
                            GameScene.Instance?.AddLight(this, item, drawX, drawY);
                        }
                    }
                }
            }
            
            // drawY + FrameInfo.Y is the top of the drawn sprite.
            int spriteTopY = drawY + FrameInfo.Y;
            
            if (profile.ShowMobileHealthbar)
            {
                spriteTopY -= 5;
                DrawHealthbar(batcher, drawX, spriteTopY, depth);
            }

            if (profile.ShowMobileNameOverhead)
            {
                if (_nameText == null)
                {
                    string name = Name;

                    if (World.OPL.TryGetNameAndData(this, out string oplname, out string opldata))
                        if (oplname.NotNullNotEmpty())
                            name = oplname;

                    if(name.NotNullNotEmpty())
                        _nameText = TextBox.GetOne(
                            name, 
                            profile.OverheadChatFont, 
                            profile.OverheadChatFontSize, 
                            Notoriety.GetHue(NotorietyFlag), 
                            TextBox.RTLOptions.DefaultCenterStroked(profile.OverheadChatWidth));
                }
                else
                {
                    _nameText.Draw(batcher, drawX - (_nameText.Width >> 1), spriteTopY - _nameText.Height, depth);
                }
            }

            FrameInfo.X = Math.Abs(FrameInfo.X);
            FrameInfo.Y = Math.Abs(FrameInfo.Y);
            FrameInfo.Width = FrameInfo.X + FrameInfo.Width;
            FrameInfo.Height = FrameInfo.Y + FrameInfo.Height;
            return true;
        }

        private const int HEALTHBAR_WIDTH = 60;
        private const int HEALTHBAR_HEIGHT = 5;

        private void DrawHealthbar(UltimaBatcher2D batcher, int x, int y, float depth)
        {
            // Centered horizontally on the sprite, placed above the sprite.
            int barX = x - (HEALTHBAR_WIDTH / 2);
            int barY = y;

            // Match the character's own draw depth so the bar sorts together with the mobile.
            float barDepth = depth + 1f;

            // Background
            batcher.Draw(
                SolidColorTextureCache.GetTexture(Color.Black),
                new Rectangle(barX, barY, HEALTHBAR_WIDTH, HEALTHBAR_HEIGHT),
                ShaderHueTranslator.GetHueVector(0, false, 1f),
                barDepth
            );

            float hitPercentage = HitsMax > 0 ? (float)Hits / HitsMax : 1f;
            hitPercentage = Math.Clamp(hitPercentage, 0f, 1f);

            int fillWidth = (int)((HEALTHBAR_WIDTH - 2) * hitPercentage);

            if (fillWidth > 0)
            {
                ushort barHue;

                if (IsPoisoned)
                {
                    barHue = 63;
                }
                else if (IsYellowHits)
                {
                    barHue = 53;
                }
                else
                {
                    barHue = Notoriety.GetHue(NotorietyFlag);
                }

                batcher.Draw(
                    SolidColorTextureCache.GetTexture(Color.White),
                    new Rectangle(barX + 1, barY + 1, fillWidth, HEALTHBAR_HEIGHT - 2),
                    ShaderHueTranslator.GetHueVector(barHue, false, 1f),
                    barDepth + 0.01f
                );
            }
        }

        private ushort GetAnimationInfo(Item item, bool isGargoyle)
        {
            if (item.ItemData.AnimID != 0)
            {
                ushort graphic = item.ItemData.AnimID;

                if (isGargoyle)
                {
                    FixGargoyleEquipments(ref graphic);
                }

                if (
                    Client.Game.UO.FileManager.Animations.EquipConversions.TryGetValue(
                        Graphic,
                        out Dictionary<ushort, EquipConvData> map
                    )
                )
                {
                    if (map.TryGetValue(item.ItemData.AnimID, out EquipConvData data))
                    {
                        _equipConvData = data;
                        graphic = data.Graphic;
                    }
                }

                return graphic;
            }

            return 0xFFFF;
        }

        private static void FixGargoyleEquipments(ref ushort graphic)
        {
            switch (graphic)
            {
                // gargoyle robe
                case 0x01D5:
                    graphic = 0x0156;

                    break;

                // gargoyle dead shroud
                case 0x03CA:
                    graphic = 0x0223;

                    break;

                // gargoyle spellbook
                case 0x03D8:
                    graphic = 329;

                    break;

                // gargoyle necrobook
                case 0x0372:
                    graphic = 330;

                    break;

                // gargoyle chivalry book
                case 0x0374:
                    graphic = 328;

                    break;

                // gargoyle bushido book
                case 0x036F:
                    graphic = 327;

                    break;

                // gargoyle ninjitsu book
                case 0x036E:
                    graphic = 328;

                    break;

                // gargoyle masteries book
                case 0x0426:
                    graphic = 0x042B;

                    break;
                //NOTE: gargoyle mysticism book seems ok. Mha!


                /* into the mobtypes.txt file of 7.0.90+ client version we have:
                 *
                 *   1529 	EQUIPMENT	0		# EQUIP_Shield_Pirate_Male_H
                 *   1530 	EQUIPMENT	0		# EQUIP_Shield_Pirate_Female_H
                 *   1531 	EQUIPMENT	10000	# Equip_Shield_Pirate_Male_G
                 *   1532 	EQUIPMENT	10000	# Equip_Shield_Pirate_Female_G
                 *
                 *   This means that graphic 0xA649 [pirate shield] has 4 tiledata infos.
                 *   Standard client handles it automatically without any issue.
                 *   Maybe it's hardcoded into the client
                 */

                // EQUIP_Shield_Pirate_Male_H
                case 1529:
                    graphic = 1531;

                    break;

                // EQUIP_Shield_Pirate_Female_H
                case 1530:
                    graphic = 1532;

                    break;
            }
        }

        private static bool GetTexture(
            ushort graphic,
            byte animGroup,
            ref byte animIndex,
            byte direction,
            out SpriteInfo spriteInfo,
            out bool isUOP
        )
        {
            spriteInfo = default;

            Span<SpriteInfo> frames = Client.Game.UO.Animations.GetAnimationFrames(
                graphic,
                animGroup,
                direction,
                out _,
                out isUOP
            );

            if (frames.Length == 0)
            {
                return false;
            }

            if (animIndex < 0)
            {
                animIndex = 0;
            }

            animIndex = (byte)(animIndex % frames.Length);

            spriteInfo = frames[animIndex];

            if (spriteInfo.Texture == null)
            {
                return false;
            }

            return true;
        }

        private static void DrawInternal(
            UltimaBatcher2D batcher,
            Mobile owner,
            Item entity,
            int x,
            int y,
            Vector3 hueVec,
            bool mirror,
            byte frameIndex,
            bool hasShadow,
            ushort id,
            byte animGroup,
            byte dir,
            bool isHuman,
            bool isEquip,
            bool isMount,
            bool forceUOP,
            float depth,
            sbyte mountOffset,
            ushort overridedHue,
            bool charIsSitting,
            bool drawAsSingleLayer = false,
            Color? outlineColor = null,
            float? shadowAnchorY = null
        )
        {
            if (id >= Client.Game.UO.Animations.MaxAnimationCount || owner == null)
            {
                return;
            }

            Span<SpriteInfo> frames = Client.Game.UO.Animations.GetAnimationFrames(
                id,
                animGroup,
                dir,
                out ushort hueFromFile,
                out _,
                isEquip,
                false
            );

            if (hueFromFile == 0)
            {
                hueFromFile = overridedHue;
            }

            SpriteInfo hdSprite = default;
            bool drawOriginalAnimation = GameScene.Instance?.DrawOriginalAnimation ?? false;
            bool testingMount = isMount && owner.IsPlayer && id == HdAnimationFrames.MountedDragon;
            int density = testingMount ? HdAnimationFrames.MountedDensity : HdAnimationFrames.PreferredDensity(id);
            byte hdFrameIndex = frames.Length > 0
                ? (byte)Math.Min(frameIndex, frames.Length - 1)
                : frameIndex;
            bool useHd = !drawOriginalAnimation && !hasShadow && !charIsSitting &&
                         (owner.IsPlayer || HdAnimationFrames.WorldEnabled(id)) &&
                         HdAnimationFrames.TryGet(batcher, id, animGroup, dir,
                             hdFrameIndex, out hdSprite, density);
            if (!useHd && !drawOriginalAnimation && density == 4 && !testingMount && !hasShadow && !charIsSitting &&
                (owner.IsPlayer || HdAnimationFrames.WorldEnabled(id)))
            {
                density = 2;
                useHd = HdAnimationFrames.TryGet(batcher, id, animGroup, dir,
                    hdFrameIndex, out hdSprite, density);
            }

            if (frames.Length == 0 && !useHd)
            {
                if (entity != null && entity.ItemData.IsLight) GameScene.Instance?.AddLight(owner, entity, x, y);
                return;
            }

            if (!useHd && frameIndex >= frames.Length)
            {
                frameIndex = (byte)(frames.Length - 1);
            }
            else if (useHd)
            {
                frameIndex = hdFrameIndex;
            }
            else if (frameIndex < 0)
            {
                frameIndex = 0;
            }

            var shadowAnchor = new Vector2(x, shadowAnchorY ?? y);
            SpriteInfo spriteInfo = useHd ? hdSprite : frames[frameIndex % frames.Length];
            float spriteScale = useHd ? owner.Scale / density : owner.Scale;

            if (spriteInfo.Texture == null)
            {
                // Only continue for sitting characters without entity and no shadow
                if (!(charIsSitting && entity == null && !hasShadow))
                {
                    return;
                }
                // Skip position calculations, go directly to shadow check
            }
            else
            {
                // Position calculations only when texture exists
                if (mirror)
                {
                    x -= (int)((spriteInfo.UV.Width - spriteInfo.Center.X) * spriteScale);
                }
                else
                {
                    x -= (int)(spriteInfo.Center.X * spriteScale);
                }

                y -= (int)((spriteInfo.UV.Height + spriteInfo.Center.Y) * spriteScale);
            }

            if (hasShadow)
            {
                var scene = GameScene.Instance;
                if (scene?.LightingPreview.OverrideTime == true)
                {
                    var preview = scene.LightingPreview;
                    float height = spriteInfo.UV.Height * spriteScale;
                    if (owner.IsFlying)
                        shadowAnchor.Y += Math.Max(0, owner.Z - owner.World.Map.GetTileZ(owner.X, owner.Y)) * 4;

                    Vector2 direction = preview.GetMobileShadowDirection();
                    if (shadowAnchorY.HasValue)
                    {
                        var projection = LightingPreview.ProjectMountedShadow(
                            shadowAnchor, new Vector2(x, y), spriteInfo.UV.Width * spriteScale, height, direction);
                        scene.QueueProjectedShadow(spriteInfo.Texture, spriteInfo.UV, projection.Bottom, mirror,
                            projection.Top, preview.MobileShadowOpacity, spriteScale, projection.Bottom.Y, projection.Right);
                    }
                    else
                    {
                        Vector2 bottom = new Vector2(x, shadowAnchor.Y)
                            + direction * (shadowAnchor.Y - y - height);
                        scene.QueueProjectedShadow(spriteInfo.Texture, spriteInfo.UV, bottom, mirror,
                            direction * height, preview.MobileShadowOpacity, spriteScale, bottom.Y);
                    }
                    return;
                }

                batcher.DrawShadow(
                    spriteInfo.Texture,
                    new Vector2(x, y),
                    spriteInfo.UV,
                    mirror,
                    depth
                );
            }
            else
            {
                ushort hue = overridedHue;
                bool partialHue = false;

                if (hue == 0)
                {
                    hue = entity?.Hue ?? owner.Hue;
                    partialHue = !isMount && entity != null && entity.ItemData.IsPartialHue;

                    if ((hue & 0x8000) != 0)
                    {
                        partialHue = true;
                        hue &= 0x7FFF;
                    }

                    if (hue == 0)
                    {
                        hue = hueFromFile;

                        if (hue == 0 && owner._equipConvData is EquipConvData equipData)
                        {
                            hue = equipData.Color;
                        }

                        partialHue = false;
                    }
                }

                hueVec = ShaderHueTranslator.GetHueVector(hue, partialHue, hueVec.Z);

                if (spriteInfo.Texture != null)
                {
                    if (isEquip && owner.IsPlayer)
                        GameScene.Instance?.AddSkaraEquipmentShadow(owner, id, animGroup);
                    if (useHd) HdAnimationFrames.RecordDraw(id, animGroup, dir, frameIndex);
                    if (testingMount) HdAnimationFrames.RecordMountedDraw(useHd ? density : 1, animGroup, dir, frameIndex);
                    var pos = new Vector2(x, y);
                    Rectangle rect = spriteInfo.UV;
                    var surface = GameScene.Instance?.ActorLighting(owner,
                        pos.Y + (rect.Height + spriteInfo.Center.Y) * spriteScale,
                        entity is Item gear ? GameScene.DefaultRoughness(gear.ItemData) : .72f) ?? default;
                    if (charIsSitting)
                    {
                        Vector3 mod = owner.CalculateSitAnimation(y, entity, isHuman, ref spriteInfo);

                        batcher.DrawCharacterSitted(
                            spriteInfo.Texture,
                            pos,
                            rect,
                            mod,
                            hueVec,
                            mirror,
                            depth + 1f,
                            surface
                        );
                    }
                    else
                    {
                        if (isMount && drawAsSingleLayer)
                        {
                            batcher.Draw(
                                spriteInfo.Texture,
                                pos,
                                rect,
                                hueVec,
                                0f,
                                Vector2.Zero,
                                spriteScale,
                                mirror ? SpriteEffects.FlipHorizontally : SpriteEffects.None,
                                depth + 1f,
                                surface
                            );
                        }
                        else
                        {
                            int diffY = (spriteInfo.UV.Height + spriteInfo.Center.Y) - (useHd ? mountOffset * density : mountOffset);

                            int value = Math.Max(1, diffY);
                            int count = Math.Max((spriteInfo.UV.Height / value) + 1, 2);

                            rect.Height = Math.Min(value, rect.Height);
                            int remains = spriteInfo.UV.Height - rect.Height;

                            // Depth step between vertical slices of the character. Lower values
                            // reduce how far the feet are pushed forward in the depth buffer, so
                            // they clip through fewer walls the mobile is standing behind.
                            int tiles = ProfileManager.CurrentProfile?.MobileDepthSliceStep ?? 2;

                            for (int i = 0; i < count; ++i)
                            {
                                batcher.Draw(
                                    spriteInfo.Texture,
                                    pos,
                                    rect,
                                    hueVec,
                                    0f,
                                    Vector2.Zero,
                                    spriteScale,
                                    mirror ? SpriteEffects.FlipHorizontally : SpriteEffects.None,
                                    depth + 1f + (i * tiles),
                                    surface
                                );

                                pos.Y += rect.Height * spriteScale;
                                rect.Y += rect.Height;
                                rect.Height = remains;
                                remains -= rect.Height;
                            }
                        }

                        if (outlineColor.HasValue)
                        {
                            Color oc = outlineColor.Value;
                            var outlineNormal = new Vector3(oc.R / 255f, oc.G / 255f, oc.B / 255f);
                            Vector3 outlineHue = ShaderHueTranslator.GetOutlineHueVector(hueVec.Z);

                            batcher.DrawOutlined(
                                spriteInfo.Texture,
                                new Vector2(x, y),
                                spriteInfo.UV,
                                outlineHue,
                                outlineNormal,
                                0f,
                                Vector2.Zero,
                                spriteScale,
                                mirror ? SpriteEffects.FlipHorizontally : SpriteEffects.None,
                                depth + 0.999f
                            );
                        }
                    }

                    int xx = (int)(-spriteInfo.Center.X * spriteScale);
                    int bottomPadding = testingMount && useHd ? 3 * density : 3;
                    int yy = (int)(-(spriteInfo.UV.Height + spriteInfo.Center.Y + bottomPadding) * spriteScale);

                    if (mirror)
                    {
                        xx = (int)(-(spriteInfo.UV.Width - spriteInfo.Center.X) * spriteScale);
                    }

                    if (xx < owner.FrameInfo.X)
                    {
                        owner.FrameInfo.X = xx;
                    }

                    if (yy < owner.FrameInfo.Y)
                    {
                        owner.FrameInfo.Y = yy;
                    }

                    if (owner.FrameInfo.Width < xx + (int)(spriteInfo.UV.Width * spriteScale))
                    {
                        owner.FrameInfo.Width = xx + (int)(spriteInfo.UV.Width * spriteScale);
                    }

                    if (owner.FrameInfo.Height < yy + (int)(spriteInfo.UV.Height * spriteScale))
                    {
                        owner.FrameInfo.Height = yy + (int)(spriteInfo.UV.Height * spriteScale);
                    }
                }

                if (entity != null && entity.ItemData.IsLight)
                {
                    GameScene.Instance?.AddLight(owner, entity, mirror ? x + (int)(spriteInfo.UV.Width * spriteScale) : x, y);
                }
            }
        }

        private Vector3 CalculateSitAnimation(
            int y,
            Item entity,
            bool isHuman,
            ref SpriteInfo spriteInfo
        )
        {
            var mod = new Vector3();

            const float UPPER_BODY_RATIO = 0.35f;
            const float MID_BODY_RATIO = 0.60f;
            const float LOWER_BODY_RATIO = 0.94f;

            if (entity == null && isHuman)
            {
                int frameHeight = spriteInfo.UV.Height;
                if (frameHeight == 0)
                {
                    frameHeight = 61;
                }

                _characterFrameStartY = y - (spriteInfo.Texture != null ? 0 : frameHeight - SIT_OFFSET_Y);
                _startCharacterWaistY = (int)(frameHeight * UPPER_BODY_RATIO) + _characterFrameStartY;
                _startCharacterKneesY = (int)(frameHeight * MID_BODY_RATIO) + _characterFrameStartY;

                if (spriteInfo.Texture == null)
                {
                    return mod;
                }
            }

            mod.X = UPPER_BODY_RATIO;
            mod.Y = MID_BODY_RATIO;
            mod.Z = LOWER_BODY_RATIO;

            if (entity != null)
            {
                float itemsEndY = y + spriteInfo.UV.Height;

                if (y >= _startCharacterWaistY)
                {
                    mod.X = 0;
                }
                else if (itemsEndY <= _startCharacterWaistY)
                {
                    mod.X = 1.0f;
                }
                else
                {
                    float upperBodyDiff = _startCharacterWaistY - y;
                    mod.X = upperBodyDiff / spriteInfo.UV.Height;

                    if (mod.X < 0)
                    {
                        mod.X = 0;
                    }
                }

                if (_startCharacterWaistY >= itemsEndY || y >= _startCharacterKneesY)
                {
                    mod.Y = 0;
                }
                else if (_startCharacterWaistY <= y && itemsEndY <= _startCharacterKneesY)
                {
                    mod.Y = 1.0f;
                }
                else
                {
                    float midBodyDiff;

                    if (y >= _startCharacterWaistY)
                    {
                        midBodyDiff = _startCharacterKneesY - y;
                    }
                    else if (itemsEndY <= _startCharacterKneesY)
                    {
                        midBodyDiff = itemsEndY - _startCharacterWaistY;
                    }
                    else
                    {
                        midBodyDiff = _startCharacterKneesY - _startCharacterWaistY;
                    }

                    mod.Y = mod.X + midBodyDiff / spriteInfo.UV.Height;

                    if (mod.Y < 0)
                    {
                        mod.Y = 0;
                    }
                }

                if (itemsEndY <= _startCharacterKneesY)
                {
                    mod.Z = 0;
                }
                else if (y >= _startCharacterKneesY)
                {
                    mod.Z = 1.0f;
                }
                else
                {
                    float lowerBodyDiff = itemsEndY - _startCharacterKneesY;
                    mod.Z = mod.Y + lowerBodyDiff / spriteInfo.UV.Height;

                    if (mod.Z < 0)
                    {
                        mod.Z = 0;
                    }
                }
            }

            return mod;
        }

        internal Rectangle GetSpriteSelectionBounds(out Point position)
        {
            position = RealScreenPosition;
            if (GameScene.Instance?.HasFlyingDragonMount(this) == true)
                position += _dragonRiderDrawOffset;
            position.Y -= 3 + (IsPlayer ? GameScene.Instance?.SkaraExhibitVisualLift ?? 0 : 0);
            position.X += (int)Offset.X + 22;
            position.Y += (int)(Offset.Y - Offset.Z) + 22;

            Rectangle bounds = FrameInfo;
            bounds.X = position.X - bounds.X;
            bounds.Y = position.Y - bounds.Y;
            return bounds;
        }

        public override bool CheckMouseSelection()
        {
            if (GameScene.Instance?.SkaraGroundOnly == true)
                return false;

            if (GameScene.Instance is { SkaraCameraRotated: false } scene &&
                scene.HitWorldDragon(this, SelectedObject.TranslatedMousePositionByViewport))
                return true;

            Point mouse = GameScene.Instance?.DragonSpriteSelectionPointer(this, SelectedObject.TranslatedMousePositionByViewport)
                ?? SelectedObject.TranslatedMousePositionByViewport;
            if (!GetSpriteSelectionBounds(out Point position).Contains(mouse))
            {
                return false;
            }

            bool isHuman = IsHuman;
            bool isGargoyle =
                Client.Game.UO.Version >= ClientVersion.CV_7000
                && (Graphic == 666 || Graphic == 667 || Graphic == 0x02B7 || Graphic == 0x02B6);

            Renderer.Animations.Animations animations = Client.Game.UO.Animations;

            ProcessSteps(out byte dir);
            if (Scenes.GameScene.Instance?.SkaraCameraDirectionOffset is int angleOffset && angleOffset != 0)
                dir = (byte)((dir + angleOffset) & 7);
            byte layerDir = dir;
            bool isFlipped = IsFlipped;
            animations.GetAnimDirection(ref dir, ref isFlipped);

            ushort graphic = GetGraphicForAnimation();
            byte animGroup = GetGroupForAnimation(this, graphic, true);
            byte animIndex = AnimIndex;

            byte animGroupBackup = animGroup;
            byte animIndexBackup = animIndex;

            SpriteInfo spriteInfo;
            bool isUop;

            if (isHuman && !IsDead)
            {
                Item mount = Mount;
                if (mount != null && !_dragonRiderModelDrawn)
                {
                    ushort mountGraphic = GameScene.Instance?.HasFlyingDragonMount(this) == true
                        ? HdAnimationFrames.MountedDragon : mount.GetGraphicForAnimation();

                    if (mountGraphic != 0xFFFF)
                    {
                        byte animGroupMount = GetGroupForAnimation(this, mountGraphic);

                        if (
                            GetTexture(
                                mountGraphic,
                                animGroupMount,
                                ref animIndex,
                                dir,
                                out spriteInfo,
                                out isUop
                            )
                        )
                        {
                            int x =
                                position.X
                                - (int)((
                                    isFlipped
                                        ? spriteInfo.UV.Width - spriteInfo.Center.X
                                        : spriteInfo.Center.X
                                ) * Scale);
                            int y = position.Y - (int)((spriteInfo.UV.Height + spriteInfo.Center.Y) * Scale);

                            if (
                                animations.PixelCheck(
                                    mountGraphic,
                                    animGroupMount,
                                    dir,
                                    isUop,
                                    animIndex,
                                    (int)((isFlipped
                                        ? x
                                            + spriteInfo.UV.Width * Scale
                                            - mouse.X
                                        : mouse.X - x) / Scale),
                                    (int)((mouse.Y - y) / Scale)
                                )
                            )
                            {
                                return true;
                            }

                            if (Mounts.TryGet(mount.Graphic, out MountInfo moutInfo))
                            {
                                position.Y += moutInfo.OffsetY;
                            }
                        }
                    }
                }
            }

            if (GetTexture(graphic, animGroup, ref animIndex, dir, out spriteInfo, out isUop))
            {
                int x =
                    position.X
                    - (int)((isFlipped ? spriteInfo.UV.Width - spriteInfo.Center.X : spriteInfo.Center.X) * Scale);
                int y = position.Y - (int)((spriteInfo.UV.Height + spriteInfo.Center.Y) * Scale);

                if (
                    animations.PixelCheck(
                        graphic,
                        animGroup,
                        dir,
                        isUop,
                        animIndex,
                        (int)((isFlipped
                            ? x
                                + spriteInfo.UV.Width * Scale
                                - mouse.X
                            : mouse.X - x) / Scale),
                        (int)((mouse.Y - y) / Scale)
                    )
                )
                {
                    return true;
                }
            }

            if (!IsEmpty && isHuman)
            {
                for (int i = 0; i < Constants.USED_LAYER_COUNT; i++)
                {
                    Layer layer = LayerOrder.UsedLayers[layerDir, i];
                    Item item = FindItemByLayer(layer);

                    if (
                        item == null
                        || (IsDead && (layer == Layer.Hair || layer == Layer.Beard))
                        || IsCovered(this, layer)
                    )
                    {
                        continue;
                    }

                    graphic = GetAnimationInfo(item, isGargoyle);

                    if (graphic != 0xFFFF)
                    {
                        animGroup = animGroupBackup;
                        animIndex = animIndexBackup;

                        if (
                            GetTexture(
                                graphic,
                                animGroup,
                                ref animIndex,
                                dir,
                                out spriteInfo,
                                out isUop
                            )
                        )
                        {
                            int x =
                                position.X
                                - (int)((
                                    isFlipped
                                        ? spriteInfo.UV.Width - spriteInfo.Center.X
                                        : spriteInfo.Center.X
                                ) * Scale);
                            int y = position.Y - (int)((spriteInfo.UV.Height + spriteInfo.Center.Y) * Scale);

                            if (
                                animations.PixelCheck(
                                    graphic,
                                    animGroup,
                                    dir,
                                    isUop,
                                    animIndex,
                                    (int)((isFlipped
                                        ? x
                                            + spriteInfo.UV.Width * Scale
                                            - mouse.X
                                        : mouse.X - x) / Scale),
                                    (int)((mouse.Y - y) / Scale)
                                )
                            )
                            {
                                return true;
                            }
                        }
                    }
                }
            }

            return false;
        }

        internal static bool IsCovered(Mobile mobile, Layer layer)
        {
            if (mobile.IsEmpty)
            {
                return false;
            }

            switch (layer)
            {
                case Layer.Shoes:
                    Item pants = mobile.FindItemByLayer(Layer.Pants);
                    Item robe;

                    //Eventine ignores pants layers
                    if ((Settings.GlobalSettings.CustomServer != Settings.CustomServers.Eventine && mobile.FindItemByLayer(Layer.Legs) != null)
                        || pants != null
                        && (
                            pants.Graphic == 0x1411 /*|| pants.Graphic == 0x141A*/
                        )
                    )
                    {
                        return true;
                    }
                    else
                    {
                        robe = mobile.FindItemByLayer(Layer.Robe);

                        if (
                            pants != null && (pants.Graphic == 0x0513 || pants.Graphic == 0x0514)
                            || robe != null && robe.Graphic == 0x0504
                        )
                        {
                            return true;
                        }
                    }

                    break;

                case Layer.Pants:

                    robe = mobile.FindItemByLayer(Layer.Robe);
                    pants = mobile.FindItemByLayer(Layer.Pants);

                    //Eventine ignores pants layers
                    if ((Settings.GlobalSettings.CustomServer != Settings.CustomServers.Eventine && mobile.FindItemByLayer(Layer.Legs) != null)
                        || robe != null && robe.Graphic == 0x0504
                    )
                    {
                        return true;
                    }

                    if (
                        pants != null
                        && (
                            pants.Graphic == 0x01EB
                            || pants.Graphic == 0x03E5
                            || pants.Graphic == 0x03eB
                        )
                    )
                    {
                        Item skirt = mobile.FindItemByLayer(Layer.Skirt);

                        if (skirt != null && skirt.Graphic != 0x01C7 && skirt.Graphic != 0x01E4)
                        {
                            return true;
                        }

                        if (
                            robe != null
                            && robe.Graphic != 0x0229
                            && (robe.Graphic <= 0x04E7 || robe.Graphic > 0x04EB)
                        )
                        {
                            return true;
                        }
                    }

                    break;

                case Layer.Tunic:
                    robe = mobile.FindItemByLayer(Layer.Robe);
                    Item tunic = mobile.FindItemByLayer(Layer.Tunic);

                    if (tunic != null && tunic.Graphic == 0x0238)
                    {
                        return robe != null
                            && robe.Graphic != 0x9985
                            && robe.Graphic != 0x9986
                            && robe.Graphic != 0xA412
                            && robe.Graphic != 0xA2CB
                            && robe.Graphic != 0xA2CA;
                    }

                    break;

                case Layer.Torso:
                    robe = mobile.FindItemByLayer(Layer.Robe);

                    if (
                        robe != null
                        && robe.Graphic != 0
                        && robe.Graphic != 0x9985
                        && robe.Graphic != 0x9986
                        && robe.Graphic != 0xA412
                        && robe.Graphic != 0xA2CB
                        && robe.Graphic != 0xA2CA
                    )
                    {
                        return true;
                    }
                    else
                    {
                        tunic = mobile.FindItemByLayer(Layer.Tunic);

                        if (tunic != null && tunic.Graphic != 0x1541 && tunic.Graphic != 0x1542)
                        {
                            Item torso = mobile.FindItemByLayer(Layer.Torso);

                            if (
                                torso != null
                                && (torso.Graphic == 0x782A || torso.Graphic == 0x782B)
                            )
                            {
                                return true;
                            }
                        }
                    }

                    break;

                case Layer.Arms:
                    robe = mobile.FindItemByLayer(Layer.Robe);

                    return robe != null
                        && robe.Graphic != 0
                        && robe.Graphic != 0x9985
                        && robe.Graphic != 0x9986
                        && robe.Graphic != 0xA412
                        && robe.Graphic != 0xA2CB
                        && robe.Graphic != 0xA2CA;

                case Layer.Helmet:
                case Layer.Hair:
                    robe = mobile.FindItemByLayer(Layer.Robe);

                    if (robe != null)
                    {
                        if (robe.Graphic > 0x3173)
                        {
                            if (robe.Graphic == 0x4B9D || robe.Graphic == 0x7816)
                            {
                                return true;
                            }
                        }
                        else
                        {
                            if (robe.Graphic <= 0x2687)
                            {
                                if (robe.Graphic < 0x2683)
                                {
                                    return robe.Graphic >= 0x204E && robe.Graphic <= 0x204F;
                                }

                                return true;
                            }

                            if (robe.Graphic == 0x2FB9 || robe.Graphic == 0x3173)
                            {
                                return true;
                            }
                        }
                    }

                    break;
            }

            return false;
        }
    }
}
