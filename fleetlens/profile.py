"""Project profile: everything specific to Fleet lives here, as data.

Adding another Rancher project later means writing another profile with the same
shape; the logic modules only read this structure.
"""

NAME = "Fleet"
ALLOWED_REPOS = ("rancher/fleet", "rancher/fleet-docs", "rancher/rancher")
DEFAULT_REPO = "rancher/fleet"

# YAML tabs, in order: (label, kind in the docs block or None, docs file, component whose mention enables marks)
YAML_TABS = (
    ("GitRepo", "GitRepo", "ref-gitrepo.md", "GitRepo"),
    ("HelmOp", "HelmOp", "helm-ops.md", "HelmOp"),
    ("Bundle", "Bundle", "ref-bundle.md", "Bundle"),
    ("fleet.yaml", None, "ref-fleet-yaml.md", "Bundle"),  # Bundle content, not a resource
)

# name -> terms that point to it in an issue (regex, case-insensitive),
# where its description comes from: ("terms", file, term) or ("section", file, title).
COMPONENTS = (
    {"name": "GitRepo", "kw": r"git\s?repos?\b|gitjob|git repository|webhook|polling|clientSecret|git-?ops",
     "desc": ("section", "ref-gitrepo.md", "GitRepo Resource")},
    {"name": "HelmOp", "kw": r"helm\s?ops?\b|helm\s?op\b",
     "desc": ("section", "helm-ops.md", "HelmOps")},
    {"name": "Bundle", "kw": r"\bbundles?\b|fleet\.yaml|dependsOn|kustomiz|diff\b|rollout|targetCustomizations",
     "desc": ("terms", "concepts.md", "Bundle")},
    {"name": "BundleDeployment", "kw": r"bundle\s?deployments?|\bBD\b|drift|correctDrift|agent",
     "desc": ("terms", "concepts.md", "BundleDeployment")},
    {"name": "Cluster", "kw": r"\bclusters?\b|downstream|registration|fleet-agent|fleet-local",
     "desc": ("terms", "concepts.md", "Downstream Cluster")},
    {"name": "ClusterGroup", "kw": r"cluster\s?groups?",
     "desc": ("section", "cluster-group.md", "Create Cluster Groups")},
    {"name": "Namespaces / Restrictions", "kw": r"namespace|GitRepoRestriction|BundleNamespaceMapping|\bproject\b|workspace",
     "desc": ("section", "namespaces.md", "Namespaces")},
    {"name": "Schedule", "kw": r"schedul|maintenance window",
     "desc": ("section", "scheduling.md", "Scheduling")},
)

BUG_LABELS = ("kind/bug", "bug")
ENHANCEMENT_LABELS = ("kind/enhancement", "enhancement", "kind/feature", "feature", "kind/refactor")

# Field names too generic to say anything about an issue
GENERIC_FIELDS = ("name", "namespace", "kind", "labels", "version", "enabled", "metadata",
                  "spec", "status", "image", "type", "value", "values", "path", "paths", "ports")

# Builders: (key, label, docs file, block kind or None, fields that start on the canvas)
BUILDERS = (
    ("gitrepo", "GitRepo", "ref-gitrepo.md", "GitRepo", ("metadata.name", "metadata.namespace", "spec.repo")),
    ("fleetyaml", "fleet.yaml", "ref-fleet-yaml.md", None, ()),
)
# Handled by the header (apiVersion/kind come from the docs block itself)
BUILDER_HEADER_FIELDS = ("apiVersion", "kind", "metadata")
# Maps the docs draw as `key: value` lines but the CRD defines as a list of items
# (ref-gitrepo.md shows `bundles:` with repeated `base:` keys, i.e. list entries).
BUILDER_LIST_GROUPS = ("spec.bundles",)

# Where the real CRDs live (the validation source, next to the docs)
CRD_REPO = "rancher/fleet"
CRD_PATH = "charts/fleet-crd/templates/crds.yaml"
CRD_DEFAULT_REF = "main"
CRD_KINDS = {"gitrepo": "GitRepo", "helmop": "HelmOp", "bundle": "Bundle"}
# fleet.yaml is not a CRD: it is the Bundle spec plus these aliases/extras
FLEETYAML_ALIASES = {"targetCustomizations": "targets"}
