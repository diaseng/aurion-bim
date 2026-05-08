# Texture Optimization

## Goals

- reduce package size
- improve viewport load time
- preserve visual quality where it matters
- avoid publishing unclear or unlicensed texture assets

## Strategy

- downscale based on asset category
- remove unused maps
- keep albedo, normal, roughness, metalness, and AO when useful
- generate smaller variants for proxies
- record every generated file in the manifest

## HF Demo

HF demo textures must be owned, generated, or explicitly licensed for public redistribution.
