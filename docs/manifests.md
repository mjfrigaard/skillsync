# Manifests and policy

`skillsync` reads three kinds of YAML manifest. All three share one shape (`apiVersion`, `kind`, `metadata`, `spec`), borrowed from [Argo CD](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/) and [Kubernetes](https://kubernetes.io/docs/concepts/overview/working-with-objects/kubernetes-objects/). Each kind has a JSON Schema in `schemas/`.

| Kind | Lives in | Says |
|---|---|---|
| `Application` | each project (`skills.app.yaml`) | which skills and agents it wants, at which revision, and which model fills each role |
| `Catalog` | the hub (`catalog.yaml`) | what exists, who owns it, its tier, and whether it is `draft`, `stable` or `validated` |
| `Policy` | the hub (`policies/`) | allowed providers, minimum catalog status, no permission grants, Agent Spec version range |

## An example Application

The manifest below is a trimmed copy of `examples/r-app-pkg/skills.app.yaml`. It wants skills, one agent and one flow, and binds the `coder` role to a model:

```yaml
apiVersion: skillsync/v1
kind: Application
metadata:
  name: r-app-pkg-example
spec:
  source: https://github.com/mjfrigaard/skillsync.git
  revision: v0.1.0
  skills: [r/r-program, r/r-test-shiny]
  agents: [r/r-shiny-app-pkg]
  flows: [r/r-test-loop]
  models:
    coder:
      type: OpenAiCompatibleConfig
      url: ${CODER_ENDPOINT}
      model_id: ${CODER_MODEL}
```

## What sync refuses

`sync` refuses, and writes nothing, when the manifest breaks a policy. It checks for:

* a provider type the policy does not allow (provider types are Agent Spec's [LLM configs](https://oracle.github.io/agent-spec/26.3.1/howtoguides/howto_llm_from_different_providers.html));
* a skill or agent below the policy's minimum status, such as `draft` when the policy requires `stable`;
* a skill whose frontmatter sets `allowed-tools`;
* an agent or flow role with no model binding;
* an agent or flow whose `agentspec_version` is outside the policy's range.

Flows add their own refusals, listed under [Flows](flows.md#skills-in-a-flow).
